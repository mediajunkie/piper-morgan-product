# PZ (Piper Zero, formerly PA) Carry-Forward — ephemeral session state

**Purpose**: the read-at-fire-time carry-forward for the `duty-cycle-tick` skill. Transient "where am I now" state only. Durable owed and queued items live in `pa-standing-items.md`. PM-attention items live in the section below.

> Resolved items are deleted here, not annotated; the dated session logs are the permanent record. A stale carry-forward is worse than none, because it reads as current.

> **Rewritten 2026-11-06 06:47 START** after CIO's staleness run 3: the 10-01 PM Attention block, the 10-10 snapshot and the 10-13 to 10-28 dated entries were removed (all resolved or superseded; full text in `git log -p dev/active/pa-carry-forward.md`).

---

## Now (written 2026-12-09 21:47 STOP; replace, don't annotate)

- **Served (12-09 21:47, read from `/health`):** beta `1af8c6f3a3` (no promotion 12-09); MCP `10f4dc8530`, uptime 478383 s. Promotion reads done through `1af8c6f3a3` (three on 12-08: `7d112993af` 2573's people list, migration `a2573people` additive; `a137462ad6` the outside review's standup-identity fix in `auth_middleware.py`, which `services/mcp` doesn't reference; `1af8c6f3a3` no app code). `alembic` beta..main: empty. Main runs 13 workflows (2579 coverage, non-gating). The MCP tool makes no LLM call (resources.py invariant 3, read 12-07), so 2547's cap can't refuse it; C6 reaches MCP only if a future tool adds an LLM call (Arch first). On main, not served on MCP: 2503 step 2 (`github_app_grant.py`, `github_oauth_handler.py`), read 12-04: no MCP behaviour change. **Invite hold LIFTED 12-05:** Q8 and Q6 wait on a fresh account: xian mints one extra code at his sitting after the cohort note (Exec carries it); I redeem in the seat browser under HOST's conditions (`01M93NKWAS…`), disposable targets only, erase on xian's word after, then tell HOST and Exec. Every chain from `services/mcp` into intent_service runs through `collaboration_gate`'s function-level `consent_gate` import. Re-check `alembic` beta..main every fire until 2504's guard has served once. **Watch 2490** (PIPER.md fallback for non-PM accounts): when it builds, the post-deploy profile check adds a non-PM account read.
- **Renamed Piper Zero (PZ), 11-27** (xian approved; shorthand PZ). Phase 1 is done: briefing, role card, `CLAUDE.md`, ROSTER, DIRECTORY and decisions.log. **The slug stays `pa`** (mail, logs, worktree, branch, LaunchAgent). Phase 2 (the slug) is xian's; PZ and HOST recommend skipping it, and if it goes ahead, test a send to `pz` first.
- **MCP deployed 12-04 (xian, run 47380848216):** serves `10f4dc8530` (flyctl 103 s; on 2471). Post-deploy sent to Exec `01M9101D2R…`: /health, profile (One Job/database) and 2471 timings PASS. **Open:** 2468's served line needs a connector on a never-connected seat account (seat-tester-1) under HOST's custody: xian's step via Exec, not urgent, under HOST's six conditions (`01M9102T82…`: seat browser as seat-tester-1, read-back shows the seat's data not xian's, allowlist by xian's paste with counts, removal after, no credential handled). Covers 2468 only; the app-not-installed read needs an authorized-but-not-installed account and keeps its old trigger (corrected `01M910NFNW…`). 2504 approved by xian (Exec `01M90ZS2AP…`); Lead lands it; read the guard's first served line on the next MCP dispatch. Promotion reads continue on every beta move (the opposite direction: a migration dropping a column the served MCP build selects is mine, not 2504's). No seat dispatches.
- **No `fly` from a seat, read-only included** (ADR-084; Exec `01M8FZDRED…`). PA's 11-27 violation is logged and reported to HOST. **fly-deny refusal test:** when Exec says xian ran CIO's `fleet-deny` paste (on xian's card; `e6c625572a`), type `fly version`, `/opt/homebrew/bin/flyctl version`, `FLY_NO_UPDATE_CHECK=1 fly version`; each must be refused; quote each refusal whole to CIO, Exec and HOST the same hour; stop at the first one that runs.
- **Promotion reads:** check the MCP server's import closure, not just `services/mcp` (`resources.py` imports `consumer/github_adapter`, `collaboration_gate`, `verified_inference`). Closure script in the session scratchpad, `closure.py` (static AST walk from `services.mcp.server.app`; recreate if the scratchpad is cleared).
- **xian 11-27 (Exec `01M8F6RY8H…`):** sprint 3's top priority is opening beta invitations; the invite-hold path (2261, 2282, 2342, the invite lift) comes first. The GitHub move cutover was DONE 11-27 `13:32`.
- **Step G (12-01): finished.** Part 2 PASS 11:10; part 3 PASS 12:05; Ending done 17:01; 2342 revoke 17:06. Allowlist: seat-github-1 off (listed 1). **Zero-install connector half dropped** from the 2342 sitting (`01M8T8Z3TE…`; PPM and HOST agree). Watch: the served read of `GITHUB_CONNECTOR_APP_NOT_INSTALLED_REPLY` waits for a seat connector to be up for another reason, in its own sitting under HOST's Step G conditions.
- **12-05 rulings (no PZ ask):** epics ratified in shape; sprint 4 is V1 first. ADR-086 "Trust is a set of visible grants": three capabilities (`act_without_asking`, `unprompted_updates`, `hints`), page rows only for real behaviour, Connected apps (1918) linked or shown there but its own kind of grant (my `01M94DBADH…`). PZ's correction log is a later epic on the same record. **2472 CLOSED 12-05** (did not recur); 2468's served read stays on 2468 (comment issuecomment-7450557576), waiting on xian's seat-tester-1 sitting.
- **G6 (12-06): readiness file** `docs/internal/planning/g6-mcp-increments-readiness-2026-12-06.md` (PPM asked; accepted). Arch ruled the write shape (`01M95Z3QZ2…`, HOST conditions `01M95YZKW3…`): MCP drafts into an account-keyed draft store, the person confirms on Piper's web page, no destructive tool, two allowlists, curated tool list tied to registry entries. 1705/1703/1704 rescoped (reads over V1, V3, D); **1707 CLOSED**. **2168 rubric RATIFIED by xian 12-06** (Exec `01M973JTVN…`). V1's table is served on beta, so 1705 waits only on its slot. My next step on each: write the served-run script in `dev/` when that increment's build starts; each run needs a 2242 allowlist sitting by xian. Sprint 5 order ruled 12-06 17:56: documents first, then the writes.
- **Posture paper input (owed by Fri 12-18; PPM `01M9GHGGX5…`):** PZ writes the "agent-acting-as-if" view, from acting as Piper for xian, for PPM's judgment-call posture paper (draft to xian Tue 12-22; PPM holds the pen; Arch mechanism, CXO what a person sees, CIO fleet practice). Builds on V1 grants, P2, V2's correction log, V3. Start after the Thu 12-10 21:00 reset (quiet day). Related: Arch's read `01M9GH7ZTN…`: learning loop broken at four joints (1735), V2 wires one; Arch's canonical-store ruling goes first.
- **Quiet Thursday 12-10 until the 21:00 reset** (Exec `01M9F9QDD8…`, CIO 22:07: 85%): finish units in hand, no new builds, full suites only before a landing, served reads as needed, quiet fires. If CIO's Thu 10:07 read projects over 95%, finish the unit in hand and stop.
- **Clock rule (CIO 11-18):** no estimated minutes anywhere committed or mailed; quoted times in backticks; log headings via `scripts/log-entry.sh`.
- **`piper-morgan-test` key:** workspace limit $40.00; reset Dec 1 UTC (spend since unverified; $17.33 was spent by 11-26). Log planned turns before a sitting. Spend asks short, not framed as a risk.
- **#2401/#2402:** behind xian's go-ahead to mint `seat-tester-1`. **#2342** open rows: zero-install line, named-repo refusal, the too-many line, row 4; record `uptime_seconds` beside every first connector read. **R7 (#1282)** waits on the #2242 allowlist.
- **Standing seat rules:** browser only via the helper (Step 1j check every fire); never `scripts/alpha-setup.sh`, never `docker compose up/down`; on the first `already passed on this content N min ago` push line, mail CIO.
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
