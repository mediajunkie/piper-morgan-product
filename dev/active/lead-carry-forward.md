# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/25/2026-12-25-0417-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-25.

## State at 2026-12-25 21:10 PST (written at the mail wake after Arch's sends cleared)

- **Beta serves `b08a72ade0`** (Web's reads on 12-25). Nothing landed tonight is served.
- **Arch's sends work again** (xian approved them in Arch's session; 01MAR9VCECRWQSNY5JC1M0VNYZ). The rule stays: a landing carries Arch's real review mail id, never a `decisions.log` line.
- **Landed on main 12-25 evening, not served** (landing note 01MARBSYJWMJZ7HTZY9RECJRRS; HOST runs a landing check on each): 2842 `5314767d4d`; floor guard 2835/2841 `cb8d5a1937`; 2844 `bc16bb0c5b`; 2837 `a9203240c0`; 2839 with 2840 `88f535276e`; 2816 `10c08f81ff`; 2843 `6dbe9625cf`; 2812 `46e4305400`. No migration in any.
- **First task in the 07:00 to 21:00 PT window:** one promotion, once main's Tests run on the landing push is green (precheck read whole, inbox re-read, dispatch in its own call, tell HOST at dispatch and when served; no code push to main while it runs). Then Web's served reads as CXO and PPM wrote them, then the closes. 2835 closes on the guard (PPM); 2841 stays open for the router fix; 2818 closes after 2839 is served and re-read; 2843's served-read list is in 01MAR0PT97N4HCMK0KJWNDR1CX.
- **2845** (`docs/` out of the image): ruled final by Arch (01MARB1V8PSH9GS71Q3SP6D6SQ); HOST accepted the measurement (01MAR6CC770SXZ3DQ6MEF01TDK). Built on branch `lead/2845-docs-out-of-image`, one commit `dc4814149a` (in `../lead-2730`), pushed as a branch. Arch-Review PASS 01MARC56189C9DN7EVPV5GEVW0. HOST Custody-Read 01MARCGP4Y0SDTAK581BYNCYDK. Waits only on xian's yes through Exec (asked 01MARC2H24B86D6KR3ZT0Q4JXD). Lands as one squash with Arch-Review and Custody-Read. After it ships Web reads beta (signed-in chat turn, to-do create, documents page load, sha named); a missing file means revert, not patch.
- **Router fix for 2841, with 2847** (the named title after the noun, filed 12-25): rule 7, bars in the PLANNED (a x6 sentinel table plus the full corpus x1, no row moving), after the guard is served. Measured 12-25: `remove <title>` routes 6 of 6; `delete <title>` and `clear <title>` are "clarify" 6 of 6 (table on issue 2841). Arch: it points at descriptions or examples for those two verbs; a description edit scatters more than an example. Arch's nit `accounts` in the guard's noun set goes with that tip.
- **Carried by Arch's reviews:** 2816's ingest-chain row and the chunk-lookup nit are on 2555 (comment 8084742713), PPM places them. Issue 2849: the config block naming `docs/` and `dev/` folders (measure whether it reaches a prompt first). Issue 2846: Arch ruled delete the whole `SemanticIndexingService` module (issue comment 8085218238); a Lead build in PPM's order, HOST reads it. Issue 2850: three error messages link to an address never served.
- **Paid runs:** none pending, none authorised. Any run needs PLANNED, HOST's GO after a fresh ledger read, then COST in its own mail.
- **2806 row 4:** build after sprint 5 work (learn-a-pattern lead line from CXO 01MAQ4G3WCYJDN48235F9MB04F; a draft ask reaches a draft).
- **The v0.9.0.1 tag push is xian's own hand.** Nothing for Lead.
- **2764 local Slack read:** blocked, no seat has a test Slack workspace; clears: xian through Exec.
- **Counts from xian's beta runs stay in private mail only** (HOST's rule): no number in a log, issue, comment or commit.

## Next, in PPM's order (PPM 01MARCE5B2VNBEZMBBMWEHNER4, 12-25 evening)

The promotion of the eight and its served reads (2845 stays out of that promotion unless xian's yes is in; Exec asks him once HOST's read of `dc4814149a` is in, 01MARCB3N9QYGCN0W307R2QXKS; if the tip changes after the read, tell Exec before it lands). Then: 2807, 2808, 2819; the router fix for 2841 with 2847 in the same PLANNED if the sentinel table can carry it (Arch's `accounts` nit rides its tip); 2846; 2850, then 2849 (both measure first). After those: D2 (2554); 2810; 2809; 2811 arms (rule 7); 2838; 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2845-docs-out-of-image` at `dc4814149a`, clean, pushed. Keep until 2845 lands.
- `../lead-2732`: on `lead/land-1225b` (the landed stack, merged into main). Free to reuse.
- `../lead-2696`: on `lead/2843-written-dates` at `3460270c3b` (landed as a squash). Free to reuse.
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
