---
last_updated: 2026-12-30
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-30 night (STOP).** Detail is in the 12-30 session log, mail and `docs/internal/operations/adr-084-custody-record.md` (rows 128 to 130). Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

## State at the close of 12-30
- Beta serves `85ba352958` (Promotion 130). 2906 (`b6957d57cc`) and 2905 (`039846c25b`) are on main, **not yet promoted**: no promotion tonight; Lead asks Exec in the morning. When it serves: my own beta health reads (twice, 20 s apart), a custody row after the last one, no beta read while it is pending. Lead's holds lift only with the Custody-Read mail I issue at dispatch.
- Main CI 14 of 14 green. Issues 2766, 2703, 2296, 2136, 1968, 1834 unchanged. Memory index headroom 63 (never prune). `mail4 check`: one old overdue on Web (not mine).

## Open, with the named blocker
- **2925** (remove `services/actions`): Custody-Read `01MB52T4PQ` and Arch PASS are in; **lands only after xian's names-only count of stored rows under the removed key is zero** (statement in `01MB52T4PQ`; result by private mail via Exec; Lead hears "zero" or "not zero"). Then my landing check.
- **Website** (private; details by mail only, nothing public beyond "dependency updates"): update one is live; second change `bc011bc84f` and docs tip `ce29bbc788` both PASSED by me; xian's one push is pending; Web reads the served site after. Xian may find a leftover mail setting at the host: if so, I rule rotate or remove.
- **2810 run (Thu 12-31):** on Lead's "ready" with tip `17d50b1c70`, fresh ledger read then GO the same turn. Caps Anthropic 3.00, OpenAI 1.00; "well past 5 total" means stop and tell Exec.
- **2904:** done. NO-GO on Anthropic, cost matched the ledger (new line 18:35:02). No rerun without a new price and my yes.
- **2683 fix** (Arch ruled; Lead plans): I price Lead's plan before any run.
- **2918:** close after Exec says xian changed the mail filter for "Alpha Health Watch". No rename of the workflow or issue title without telling Exec.
- **2716:** count read, nothing to clear; my close was refused by the classifier; Exec is asking xian. Not retried another way. **2703:** data clean, Arch's ruling pending. **2710:** HOST and Arch ruling owed (whether delete reaches rows linked only inside details).
- **2473:** xian looks at "last used" again about Mon 01-04, then deletes the two old Google clients (30 days to restore). If the date moved, I rule the keychain read first.
- **Seat test key:** xian's card is `seat-github-1` only, using `seat_session.py --save-key` by hand (yes from me); `validated: no` means `--remove-key` recovery. Web stays off that account until Exec says done.
- **Branch sweep** (CIO): squash-line rule `cio/sweep-squash-line` `05a2f567c6`: **my Custody-Read PASS sent `01MB5A31E9`** (`21:45`, after the log closed; log it in the next day's first entry; landing check when CIO squashes); still to review: the ceiling change 25 to 100 once xian says yes; condition: a forged-line test showing a branch with unlanded work is kept. Tags for six leftover branches: schema-dump branch gets a names-only check first.
- **Counts:** five counts run by xian; nothing left owed except the 2925 line. No number in any log.
- **Transcript rule R-2026-12-30-a:** I read only my own transcripts; counting scripts may run; the denial scan is landed (`a5f49bb683`, my Custody-Read).
- Standing: weekly `mail-repo-pusher-watch` and `mailboxes-repo-scan`; `beta-rollback-token-rotation` due 2027-11-30; `alpha-name-probes` owed with Arch when the alpha name retires; Promotion 59 row when xian's rows arrive; 2643 ceiling stays 20 until my word; 2161 notice table and admin write route get my read at build.

## Rules that bit today
Public text never names what a leftover item is or what an alert says (a log entry was refused for it). A close comment that states a live-store result is refused: the verdict goes by private mail. "Own seat" in a script is advisory only. Never read the key file; the tool checks it.
