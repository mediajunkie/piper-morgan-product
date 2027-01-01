---
last_updated: 2026-12-31
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-31 night (STOP).** Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

## State at the close of 12-31 (STOP)
- Beta serves `c9d5df719b` (Promotion 134 row written; rows 131 to 134 today). Main CI 14 of 14 green. Issues 2766, 2703, 2296, 2136, 1968, 1834 unchanged, plus new **2940** (Secret Scan install failure should read "not run"; my custody read and Arch's review at build). Memory headroom 63 (never prune). `mail4 check`: four old overdues, all on Web (not mine). The ADR-index drift line from `check-derived-drift.sh` is not mine (Docs or Arch regenerates).
- Detail is in the 12-31 session log, mail and `docs/internal/operations/adr-084-custody-record.md`.

## Open, with the named blocker
- **2797 (b) stage 2:** tip `dee459d986` read (my Custody-Read `01MB6TVQE4` covers it; reply `01MB7KMJ9Y`). **GO at my first fire after midnight Pacific (01-01 06:26)** on a fresh ledger read, if the tip is unchanged; about 4.76 (5.70 at caps). Bar is CXO's: no corpus row moves. Then my landing check when it lands. Anthropic day was 9.001239 at 19:09 (December 96.90); OpenAI day 0.
- **2939** stays open for the sprint 6 create-namer lever: my Custody-Read at build on four conditions (message and one candidate only; one call, no retry, namer filter and key path, refusal keeps today's write; accepted only if it names the candidate and passes the reader's check; my `Custody-Read:` id in the commit, tip read is the tip that lands). A paid run needs its own price and GO.
- **2810:** xian withdrew his yes 13:40; gate parked locally (`319cf76083`, unpushed); moot until xian is asked again.
- **2940:** build gets my custody read and Arch's review.
- **2925** (remove `services/actions`): lands only after xian's names-only count is zero (result by private mail via Exec); then my landing check.
- **Website** (private; details by mail only): xian's one push pending; Web reads the served site after.
- **Branch sweep** (CIO): first Monday 01-04: read the deleted-branch list once against `git cherry`; if xian says yes to a limit of 100, read the one-line workflow diff, kept-list untouched.
- **Seat key:** `seat-github-1` done (old key lapses 2027-01-15); ask on 01-04 whether other seats' accounts are done if nothing is recorded.
- **2918:** close after xian changes the Gmail filter. **2716:** close needs Exec's or xian's word. **2703 and 2710:** Arch's shape ruling. **2473:** about 01-04 xian re-checks "last used", then deletes.
- **Standing:** weekly `mail-repo-pusher-watch` and `mailboxes-repo-scan`; `beta-rollback-token-rotation` due 2027-11-30; `alpha-name-probes` owed with Arch; 2643 ceiling stays 20; 2161 notice table and admin write route get my read at build.
- **Public-note rule R-2026-12-31-a:** plain wording only, never how a check works or is got around; never a credential, a person's details or an unserved hole; the note lands after the promotion that serves the removal; Arch checks first.

## Rules that bit today
Public text never names what a leftover item is or what an alert says (a log entry was refused for it). A close comment that states a live-store result is refused: the verdict goes by private mail. "Own seat" in a script is advisory only. Never read the key file; the tool checks it.
