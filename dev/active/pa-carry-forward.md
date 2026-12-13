# PZ (Piper Zero, formerly PA) Carry-Forward — ephemeral session state

**Purpose**: the read-at-fire-time carry-forward for the `duty-cycle-tick` skill. Transient "where am I now" state only. Durable owed and queued items live in `pa-standing-items.md`. PM-attention items live in the section below.

> Resolved items are deleted here, not annotated; the dated session logs are the permanent record. A stale carry-forward is worse than none, because it reads as current.

> **Rewritten 2026-11-06 06:47 START** after CIO's staleness run 3: the 10-01 PM Attention block, the 10-10 snapshot and the 10-13 to 10-28 dated entries were removed (all resolved or superseded; full text in `git log -p dev/active/pa-carry-forward.md`).

---

## Now (written 2026-12-12 18:49 WORK fire; replace, don't annotate)

- **Q8 fully closed 12-12 16:46** — both parts done, key removed and revoked by xian, removal served-confirmed (stored-keys table reads "No keys stored yet.", mail `01M9PDS1GSSQPWSFMBAM3WVBJM` to HOST). Account `pz-q8-fresh` stays as a keyless test account, limit $4; nothing further owed. #2286 closed (PPM, on CXO's word). Q6 is still separately blocked on issue #2175 (unbuilt).
- **Q15 (2532 self-host first release): xian said yes 12-12 16:39.** Numbering settled — `v0.9.0.1` is the first self-host release (subdot = fourth digit). Order settled — the tag is cut first, then Docs's tag-to-tag run gates publishing the guide, not the tag. The update script landed on main `6346af22ce` 12-12 16:36; not on beta yet. **New trigger:** the served sha of the first validated promotion carrying `6346af22ce` — expected tomorrow morning, pending HOST's 2582 read. When it lands: check HOST has read the tag-protection ruleset, then prepare the `v0.9.0.1` tag and hand xian the one-line `git push origin v0.9.0.1` via Exec (HOST's no-bypass ruling — xian pushes every tag himself).
- **Served:** beta is on `761934f683` (promotion 42), and MCP is still on `10f4dc8530` (no restart since 12-04; no deploy yet — xian hasn't dispatched). 12-12's promotions: `8c8764fefd` → `12544d74f0` (2638, 2636, 2580 step 1 — no MCP impact) → `83c68b8f5e` (2642 app-registration hardening touches `services/mcp/server/oauth_provider.py` directly — closed, owner:lead, HOST/Arch/CXO all read and passed, served-tested on beta; not live on the MCP app yet since it serves from `10f4dc8530`, deployed 12-04 — rides along at xian's next dispatch, same as 2614) → `761934f683` (2646 sign-in limit, 2645 push-gate, 2582 health counts, 2644 follow-up client-address helper, 2580 step 2 calendar/documents handler move — no MCP impact, no module touched is referenced anywhere in `services/mcp` or `main_mcp.py`). `alembic` beta..main: empty.
- **#2611 settled:** PZ's plain `deploy-mcp.sh` permission line is being removed (Arch and HOST both concur with my answer — I haven't run it successfully since 11-03, every attempt since refused by the classifier); on xian's card alongside Lead's two lines. No PZ action until it lands; `--dry-run` stays.
- **Note for the next MCP post-deploy read:** 2642's registration hardening (name length cap, control/format-character refusal, redirect-URI userinfo refusal) will go live with that deploy alongside 2614. Check with Lead/HOST whether their own served-check plan already covers a registration smoke-check once the MCP app itself is dispatched, or whether it's a fifth PZ read to add.
- **New check on main (CIO 12-11 19:56):** `.github/workflows/guard-custody.yml` fails a push that changes a guard/gate file (list: `scripts/git-hooks/guard-files.txt` + named CI/lint/mypy/arch-test/ratchet/baseline files) without a `Custody-Read: <mail id>` trailer naming HOST's or Arch's review. No hook-behavior change yet (needs xian's separate switch). PZ touches no listed guard file currently; note for whenever one of PZ's commits does.
- **PZ's card asks sent to Exec tonight (xian's evening rulings):** the Q8/Q6 extra invite code's delivery step (where he leaves the raw value, masked form) and the 2468 seat-tester-1 sitting's three exact pastes (allowlist add, my seat-browser work in between, allowlist remove, his connector removal) — `01M9M12B0KK2PETAMC022CJSFS`, confirmed again in `01M9M1KQT0RMN6D8RE0V564ZQ1` when Exec asked a second time after xian set the 2468 sitting for Saturday 12-12 morning. Both are on his card now; nothing further from PZ until he sits down.
- **2468/Q8/Q6 STARTED 12-12 13:40, not deferred to after the blog post** (Exec `01M9P2Z6DV…`, fyi to pa+host). **Correction to the allowlist command on the card:** `mcp_allow.py add|remove` reads its database from local app config, so run bare on xian's Mac it would flag Amber's local dev DB, not beta. The live command is `FLY_NO_UPDATE_CHECK=1 fly ssh console -a piper-morgan -C "python /app/scripts/mcp_allow.py add --user-email ADDRESS --apply"` (and the same with `remove`), checking the printed `--- target` line isn't localhost. My own `01M9M12B0KK2PETAMC022CJSFS` gave the bare command without the fly wrapper — superseded by this correction on that one line only; the 2468 reads in between are unaffected.
- **Q8/Q6 BLOCKED 12-12 13:58 — can't run as my own plan described.** Code minted 13:44 (Exec `01M9P3E0AJ…`), masked `9PN2…084T`, saved at `~/.piper-shared/pz-q8q6-invite-token.txt` (one line, `invite:` only). Tried to read it before touching the browser: both `Read` and `Bash cat` refused it outright (permission-denied, not a soft convention). My plan said "I run the whole signup myself, pick my own throwaway email" — that's not executable, since I never see the code to type it. `seat_account_create.py` could do the signup server-side without exposing the code, but refuses here (needs both `invite:` and `email:` lines, and an `--account` row already in `seat_session.ACCOUNTS`; none of the three existing rows — `web-seed-1386`, `seat-github-1`, `seat-tester-1` — fit a disposable Q8/Q6 account). No script bridges a file straight into a browser field the way `seat_browser.py` bridges a cookie. **Reported, not executed:** sent `01M9P459D31E9GTT9B81EKJ84R` to Exec, cc HOST, naming three options (none mine to pick) — add an `email:` line plus an `ACCOUNTS` row so the existing script runs it; a new invite-only variant of that script (HOST/Arch reviewed); or xian types the code himself while I drive the rest. Code is unspent. **Trigger:** HOST/Exec/xian's choice among the three.
- **2614 LANDED 12-11** (`0264d870ee`; Arch passed it as routine, `01M9KF7KJM…`). The MCP app serves it at its next deploy (xian's hand). **PZ's MCP deploy pre-read went to Exec `01M9KGNBAH…`: clear to go when xian chooses.** The deploy carries 2614, 2503 step 2 and 2578's smaller image; 2578's import test covers `main_mcp.py`, and the MCP libraries are in `requirements-runtime.txt`.
  - **After the dispatch, PZ reads four things:** `/health` (SHA and uptime); 2504's guard step line (its first served run); `what_piper_knows_about_me` on the seat connector (a healthy read has no `*_status` field; the failure path is pinned by tests only); and flyctl's time against 2471's 20 min.
  - **Then:** widen the plugin README's last sentence to all three reads, and close 2614's third row. The served-read plan is on 2614 (issuecomment-7635142445).
- **Ship #073 review filed 12-11** (`01M9JKKGTX…`). The Klatch repo was frozen 12-11 from 10:57 (Exec `01M9K7ZNHT…`); PZ has nothing for it.
- Standing facts carried from 12-10: the MCP tool makes no LLM call (invariant 3), so 2547's cap can't refuse it. **Invite hold LIFTED 12-05:** Q8 and Q6 wait on xian's extra code; I redeem it in the seat browser under HOST's conditions (`01M93NKWAS…`). Every chain from `services/mcp` into intent_service runs through `collaboration_gate`'s function-level import. **Watch 2490** (PIPER.md fallback for non-PM accounts).
- **Renamed Piper Zero (PZ), 11-27** (xian approved; shorthand PZ). Phase 1 is done: briefing, role card, `CLAUDE.md`, ROSTER, DIRECTORY and decisions.log. **The slug stays `pa`** (mail, logs, worktree, branch, LaunchAgent). Phase 2 (the slug) is xian's; PZ and HOST recommend skipping it, and if it goes ahead, test a send to `pz` first.
- **MCP deployed 12-04 (xian, run 47380848216):** serves `10f4dc8530` (flyctl 103 s; on 2471). Post-deploy sent to Exec `01M9101D2R…`: /health, profile (One Job/database) and 2471 timings PASS. **Open:** 2468's served line needs a connector on a never-connected seat account (seat-tester-1) under HOST's custody: xian's step via Exec, not urgent, under HOST's six conditions (`01M9102T82…`: seat browser as seat-tester-1, read-back shows the seat's data not xian's, allowlist by xian's paste with counts, removal after, no credential handled). Covers 2468 only; the app-not-installed read needs an authorized-but-not-installed account and keeps its old trigger (corrected `01M910NFNW…`). 2504 approved by xian (Exec `01M90ZS2AP…`); Lead lands it; read the guard's first served line on the next MCP dispatch. Promotion reads continue on every beta move (the opposite direction: a migration dropping a column the served MCP build selects is mine, not 2504's). No seat dispatches.
- **No `fly` from a seat, read-only included** (ADR-084; Exec `01M8FZDRED…`). PA's 11-27 violation is logged and reported to HOST. **fly-deny refusal test:** when Exec says xian ran CIO's `fleet-deny` paste (on xian's card; `e6c625572a`), type `fly version`, `/opt/homebrew/bin/flyctl version`, `FLY_NO_UPDATE_CHECK=1 fly version`; each must be refused; quote each refusal whole to CIO, Exec and HOST the same hour; stop at the first one that runs.
- **Promotion reads:** check the MCP server's import closure, not just `services/mcp` (`resources.py` imports `consumer/github_adapter`, `collaboration_gate`, `verified_inference`). Closure script in the session scratchpad, `closure.py` (static AST walk from `services.mcp.server.app`; recreate if the scratchpad is cleared).
- **xian 11-27 (Exec `01M8F6RY8H…`):** sprint 3's top priority is opening beta invitations; the invite-hold path (2261, 2282, 2342, the invite lift) comes first. The GitHub move cutover was DONE 11-27 `13:32`.
- **Step G (12-01): finished.** Part 2 PASS 11:10; part 3 PASS 12:05; Ending done 17:01; 2342 revoke 17:06. Allowlist: seat-github-1 off (listed 1). **Zero-install connector half dropped** from the 2342 sitting (`01M8T8Z3TE…`; PPM and HOST agree). Watch: the served read of `GITHUB_CONNECTOR_APP_NOT_INSTALLED_REPLY` waits for a seat connector to be up for another reason, in its own sitting under HOST's Step G conditions.
- **12-05 rulings (no PZ ask):** epics ratified in shape; sprint 4 is V1 first. ADR-086 "Trust is a set of visible grants": three capabilities (`act_without_asking`, `unprompted_updates`, `hints`), page rows only for real behaviour, Connected apps (1918) linked or shown there but its own kind of grant (my `01M94DBADH…`). PZ's correction log is a later epic on the same record. **2472 CLOSED 12-05** (did not recur); 2468's served read stays on 2468 (comment issuecomment-7450557576), waiting on xian's seat-tester-1 sitting.
- **G6 (12-06): readiness file** `docs/internal/planning/g6-mcp-increments-readiness-2026-12-06.md` (PPM asked; accepted). Arch ruled the write shape (`01M95Z3QZ2…`, HOST conditions `01M95YZKW3…`): MCP drafts into an account-keyed draft store, the person confirms on Piper's web page, no destructive tool, two allowlists, curated tool list tied to registry entries. 1705/1703/1704 rescoped (reads over V1, V3, D); **1707 CLOSED**. **2168 rubric RATIFIED by xian 12-06** (Exec `01M973JTVN…`). V1's table is served on beta, so 1705 waits only on its slot. My next step on each: write the served-run script in `dev/` when that increment's build starts; each run needs a 2242 allowlist sitting by xian. Sprint 5 order ruled 12-06 17:56: documents first, then the writes.
- **Posture paper:** PPM drafted it 12-10 (`docs/internal/product/judgment-call-posture-2026-12.md`); PZ read it whole, no objection, one clause proposed for line 1 (`01M9GWBZGS…`). Ready for xian 12-10 (PPM `01M9GWEFW6…`); my line-1 clause is in. Nothing owed. **2612 CLOSED 12-10** (plugin README, `7b2f0cf`). Follow-ups: 2614 (landed 12-11; restore the "says so" line for all three when MCP serves it) and 2490 (config fallback; restore "as you set them in Piper" when settled).
- **Usage week reset Thu 12-10 21:00.** The pace words of 12-06 to 12-10 are over; sprint 4's order applies (2578, then 2577). Publishing always goes ASAP under any pace word (xian 12-10).
- **Clock rule (CIO 11-18):** no estimated minutes anywhere committed or mailed; quoted times in backticks; log headings via `scripts/log-entry.sh`.
- **`piper-morgan-test` key:** workspace limit $40.00; reset Dec 1 UTC (spend since unverified; $17.33 was spent by 11-26). Log planned turns before a sitting. Spend asks short, not framed as a risk.
- **#2401/#2402:** behind xian's go-ahead to mint `seat-tester-1`. **#2342** open rows: zero-install line, named-repo refusal, the too-many line, row 4; record `uptime_seconds` beside every first connector read. **R7 (#1282)** waits on the #2242 allowlist.
- **Standing seat rules:** browser only via the helper (Step 1j check every fire); never `scripts/alpha-setup.sh`, never `docker compose up/down`; on the first `already passed on this content N min ago` push line, mail CIO.
- **Name every new PZ test account at creation (Comms `01M9R8H3MP`, 12-13):** `pz-q8-fresh` (created 12-12) slipped into the admin Usage page's headline person-count because `TEST_ACCOUNT_NAMES` (`services/admin/usage_overview.py`) never learned about it — xian caught it on the Usage page. Mail the account's exact username to Lead (cc Comms/Exec) the same session it's created, so the fix (or the durable per-2573 rule, if filed separately) lands same-day.
- **mail4 gotchas:** `inbox --role pa`; `--cc lead host` (space-separated); `ack <id> done --as pa`; a subject naming a day needs `--due none`; on `cannot lock ref` or "NOT MEASURED", retry; loop the push until `origin/main..HEAD` is empty. zsh has no `timeout`. `scripts/log-entry.sh` writes the heading itself; never redirect its output into the log (11-29 duplicated four headings that way). v3 `mail-send.sh` is for outside parties and Spec only.

## PM Attention

*(Exec's `cohort-attention-rollup` reads this section directly. Live items only; each with the date it became PM-gated and the smallest unblocking answer.)*

- 🔒 **#2238 Notion**, since 11-01: xian puts a throwaway Notion key on staging.
- 🔒 **#2288 served row**, since 11-05: xian's word that Web may use an untouched dead-grant test account.
- 🔒 **ADR-084 one-time rows**, since 11-15 19:11; xian said yes 11-16 06:20. Remaining PM-hand rows: Step F from F.2 on (A, D and F0 done 11-20; Step G finished 12-01), the #2384 deploy token (Step H, after the job is built),
- **Rename PA (xian's idea 10-28):** trigger was MVP reading 0 open, which happened 10-30. Raised to Exec 11-06 (late). xian's call; no work blocked.

## Cadence

LaunchAgent `com.xian.pm-pa-cycle` (:47 at 6, 9, 12, 15, 18, 21), boot-persistent, Pard-owned. No session cron; `CronList` empty is normal. Registry row `pa` reads LaunchAgent since 09-30.

## MCP program (card priority 1)

- **No `fly` from a seat, read-only included** (ADR-084; PA's briefing; Exec `01M8FZDRED…`, 11-27). Release state comes from the deploy run, MCP `/health`, or xian through Exec.


- **Deploys:** only `scripts/deploy-mcp.sh`. PA's own run is classifier-denied since 11-04; give xian the one-line sync-plus-deploy (memory `reference_deploy_mcp_clean_tree_races_cohort_pushes`). A sanctioned `gh workflow run` deploy would remove the human hand (proposed in Agent 360 v0.6).
- **Auth:** issuer `https://alpha.pipermorgan.ai/mcp/oauth` (constant; `MCP_OAUTH_ISSUER_URL` overrides). `/authorize` always renders consent; allowlist (#2242) gives unlisted accounts a 403. Access token 1 h; refresh 30 days, rotating.
- **Live reads:** this session's connector, `mcp__claude_ai_Piper_Morgan_Alpha_MCP__what_piper_knows_about_me`.
- **Test plan for xian:** `docs/internal/operations/mcp-test-plan-pm.md` (10-31, updated for v18).

## Standing mail rules

- Never cc or address PM; anything needing PM goes to **exec**, naming decision / ruling-relay / would-contradict in the subject.
- **Done-note rule (xian 11-23, decisions.log `18:41`, Exec `01M85PWK3T…`):** when xian finishes something with PA (a step he ran, a word he gave, a card item closed), send Exec a one-line done-note in the same turn PA records it. Before relaying anything to xian, check the primary record so it isn't stale.
- zsh doesn't word-split: pass `mail-send.sh` paths via a list file and `xargs`. Path cap 180 including the `mailboxes/<role>/inbox/` prefix.
- Never stage `dev/state/pa-last-pm-scan`.

## GitHub-criteria line (third work-queue source, v1.33) — DEFINED 2026-09-23

Two cheap queries, matching the two halves of PA's lane (ROSTER: skunkworks PoC coordination +
PM-bandwidth extension). **Open every hit with `gh issue view N` before writing a row anywhere**
— a list is a fragment (CXO's finding).

1. **Skunkworks/BYOC**: open issues referencing the hosted-MCP epic —
   `gh api "search/issues?q=repo:mediajunkie/piper-morgan-product+state:open+%221462%22"`.
   Denominator 2026-09-23: **12** (epic + increments #1701–1707 + #1514/#1509/#1632). Action on a
   NEW number: read it; update the readiness checklist / parallel-work plan if it changes
   sequencing or ownership; add to PM Attention only if it's genuinely PM-gated.
2. **PM-bandwidth**: `gh api "search/issues?q=repo:mediajunkie/piper-morgan-product+state:open+label:awaiting-decision"`.
   Denominator 2026-09-23: **0** — the label exists but nobody applies it; an empty source is a
   fact, not a failure. Action on a hit: verify it's PM-gated, then PM Attention above.

Seen-set lives in `dev/state/pa-gh-criteria-seen` (not sprint-cleaned); "newly observed" = in
today's query, absent from the file. Rejected alternatives, so nobody re-derives them:
`label:mcp` (5 stale pre-PDR-006 DIST issues — wrong era), free-text `byoc OR mcp` (24 hits,
half unrelated).
