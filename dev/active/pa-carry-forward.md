# PZ (Piper Zero, formerly PA) Carry-Forward — ephemeral session state

**Purpose**: the read-at-fire-time carry-forward for the `duty-cycle-tick` skill. Transient "where am I now" state only. Durable owed and queued items live in `pa-standing-items.md`. PM-attention items live in the section below.

> Resolved items are deleted here, not annotated; the dated session logs are the permanent record. A stale carry-forward is worse than none, because it reads as current.

> **Rewritten 2026-11-06 06:47 START** after CIO's staleness run 3: the 10-01 PM Attention block, the 10-10 snapshot and the 10-13 to 10-28 dated entries were removed (all resolved or superseded; full text in `git log -p dev/active/pa-carry-forward.md`).

---

## Now (written 2026-12-03 21:47 STOP; replace, don't annotate)

- **Served (12-01 21:47, read from `/health`):** beta `8dbd326617` (promoted twice after 18:47: `ed52b7f68e`, then `8dbd326617`). **MCP `c303931894`**, uptime 463923 s, no restart since 11-26. Promotion reads done through `8dbd326617` (2476, 2489, 2195, 2410): no MCP impact; every chain from `services/mcp` into intent_service runs through `collaboration_gate`'s function-level `consent_gate` import (line 509). MCP changes on main and not served: 7 commits in `services/mcp/consumer` (see the HOLD line); only `github_adapter` is reached. Read `/health` every fire; beta `016b433cf6` (read 12-02 18:47); re-read only commits after it (2457 `8069ee3911`, `d37ee6dd24` read 12-03 21:47: model column, see HOLD). **Run `path.py` with FILE PATHS** (fixed to accept modules 12-03; it printed false 'unreached' for module names 12-01 21:47 to 12-02 18:47). **Watch 2490** (Fast Follow, latent; PIPER.md fallback for non-PM accounts): when it builds, the post-deploy profile check adds a non-PM account read (expect empty projects, a nothing-on-file source).
- **Renamed Piper Zero (PZ), 11-27** (xian approved; shorthand PZ). Phase 1 is done: briefing, role card, `CLAUDE.md`, ROSTER, DIRECTORY and decisions.log. **The slug stays `pa`** (mail, logs, worktree, branch, LaunchAgent). Phase 2 (the slug) is xian's; PZ and HOST recommend skipping it, and if it goes ahead, test a send to `pz` first.
- **2282 row 1 read-back (12-03):** after xian does step 3 on his 12-04 card (beta GitHub Disconnect, then Connect), one `what_piper_knows_about_me` read through xian's connector: expect `github_issues.available: true`, assignee `mediajunkie`. To Exec, PPM, HOST. Trigger: Exec's mail that he's done it.
- **MCP deploy RE-HELD (12-03 21:47) on 2457's migration:** main since `8069ee3911` adds `ConnectorBinding.external_account_id` (migration `x2457extid`); the MCP app selects the whole model via `github_adapter` → `ConnectorBindingRepository`. Order: Lead's promotion carrying 2457 + `x2457extid` (xian's YES 12-03 22:19, Exec `01M8ZV9QR1…`; window opens 07:00), then re-read main for MCP impact, then tell Exec it's clear and xian runs the dispatch line. Told Exec `01M8ZSJ860…` (card change). Before that:  2471 on main `e3ab8651b5`; 2500 promotion ran. My `gh workflow run` was refused by the auto-mode classifier; asked xian via Exec `01M8W7N92Z…` (one line). Earlier: 2471 built (`fb9dbf133e`, Lead `01M8VXV0WD…`; HOST no objection; Arch: conforms, `01M8VYB0XH…`). Lead pushes it after the 2492/2496 promotion (waiting on a GitHub Actions outage). **Then I dispatch** `gh workflow run fly-deploy.yml -f deploy_mcp=true` from main, not while a promotion runs; reply `01M8VXYXTF…`. Watch: `git log origin/main -- .github/workflows/fly-deploy.yml` for `fb9dbf133e`'s change. The deploy carries 7 `services/mcp/consumer` commits (2449 ×2, 2448, 2261 ×3, 2468); the MCP server reaches them only via `github_adapter`, and the served connector line stays "Connect GitHub to continue." After: `/health` sha and `uptime_seconds`; 2468's served read on an account with no GitHub connection; a profile read through xian's connector (expect `["One Job"]`, source database). Put the run id and the MCP step's two timestamps on 2471. On a timeout: read `/health` and the run, never re-dispatch, send to Exec for xian's Fly read. 2472 stays open for its cause.
- **No `fly` from a seat, read-only included** (ADR-084; Exec `01M8FZDRED…`). PA's 11-27 violation is logged and reported to HOST. **fly-deny refusal test:** when Exec says xian ran CIO's `fleet-deny` paste (on xian's card; `e6c625572a`), type `fly version`, `/opt/homebrew/bin/flyctl version`, `FLY_NO_UPDATE_CHECK=1 fly version`; each must be refused; quote each refusal whole to CIO, Exec and HOST the same hour; stop at the first one that runs.
- **Promotion reads:** check the MCP server's import closure, not just `services/mcp` (`resources.py` imports `consumer/github_adapter`, `collaboration_gate`, `verified_inference`). Closure script in the session scratchpad, `closure.py` (static AST walk from `services.mcp.server.app`; recreate if the scratchpad is cleared).
- **xian 11-27 (Exec `01M8F6RY8H…`):** sprint 3's top priority is opening beta invitations; the invite-hold path (2261, 2282, 2342, the invite lift) comes first. The GitHub move cutover was DONE 11-27 `13:32`.
- **Step G (12-01): finished.** Part 2 PASS 11:10; part 3 PASS 12:05; Ending done 17:01; 2342 revoke 17:06. Allowlist: seat-github-1 off (listed 1). **Zero-install connector half dropped** from the 2342 sitting (`01M8T8Z3TE…`; PPM and HOST agree). Watch: the served read of `GITHUB_CONNECTOR_APP_NOT_INSTALLED_REPLY` waits for a seat connector to be up for another reason, in its own sitting under HOST's Step G conditions.
- **Step G (a) seat check, next PZ action on xian's word via Exec.** State (Exec `01M8PEY23F…`, from Exec's 11-29 log): xian added "Piper Morgan (seat)" at `https://mcp.pipermorgan.ai/mcp?client=seat` on 11-29; the bare URL was refused again, the query-string URL accepted (steps doc updated). Not yet done: the Connect, the sign-in as seat-github-1, the Allow. Until then the server doesn't appear in PZ's list, and that's expected, not a failure; **read Exec's log before calling the step stalled** (PZ's 11-30 06:47 mail got this wrong). On Exec's word: ListMcpResources (ask Exec for a restart if missing); `piper://me/profile` names seat-github-1; `piper://me/github/issues` shows `pipermorgan/piper-test` only (quote names as returned; "piper-morgan-test" in the custody record is HOST's to settle from xian's installed-apps read); quote `uptime_seconds`; one read of xian's own connector; results to Exec and HOST the same hour; then part 3 to HOST. If (a) fails: remove the seat connector at once, then (c) per the steps file. Then the zero-install read (xian said wait), the revoke (machine account's own authorization only; never uninstall the App from the org; a reconnect before Web's 2469 turn 1 is xian's hand), PZ's last read. Exec mails Lead to pause promotions while xian is in an active step. Q14: switch Step G to `--username` when 2445 is served.
- **Clock rule (CIO 11-18):** no estimated minutes anywhere committed or mailed; quoted times in backticks; log headings via `scripts/log-entry.sh`.
- **`piper-morgan-test` key:** workspace limit $40.00; reset Dec 1 UTC (spend since unverified; $17.33 was spent by 11-26). Log planned turns before a sitting. Spend asks short, not framed as a risk.
- **#2401/#2402:** behind xian's go-ahead to mint `seat-tester-1`. **#2342** open rows: zero-install line, named-repo refusal, the too-many line, row 4; record `uptime_seconds` beside every first connector read. **R7 (#1282)** waits on the #2242 allowlist.
- **Standing seat rules:** browser only via the helper (Step 1j check every fire); never `scripts/alpha-setup.sh`, never `docker compose up/down`; on the first `already passed on this content N min ago` push line, mail CIO.
- **mail4 gotchas:** `inbox --role pa`; `--cc lead host` (space-separated); `ack <id> done --as pa`; a subject naming a day needs `--due none`; on `cannot lock ref` or "NOT MEASURED", retry; loop the push until `origin/main..HEAD` is empty. zsh has no `timeout`. `scripts/log-entry.sh` writes the heading itself; never redirect its output into the log (11-29 duplicated four headings that way). v3 `mail-send.sh` is for outside parties and Spec only.

## PM Attention

*(Exec's `cohort-attention-rollup` reads this section directly. Live items only; each with the date it became PM-gated and the smallest unblocking answer.)*

- 🔒 **#2242 removal check**, since 11-03: Exec agreed 11-16 (`01M7KN3SAN…`). It is now Step G part 3 on `seat-github-1`. Arch said it conforms with two additions, and HOST asked two small things; all four are in `50ebf686e0`; Arch's final read (11-16 18:47): conforms. It runs in xian's Step G sitting; no separate card. The MCP test-plan card was cut as overtaken.
- 🔒 **#2238 Notion**, since 11-01: xian puts a throwaway Notion key on staging.
- 🔒 **#2288 served row**, since 11-05: xian's word that Web may use an untouched dead-grant test account.
- 🔒 **ADR-084 one-time rows**, since 11-15 19:11; xian said yes 11-16 06:20. Remaining PM-hand rows: Step F from F.2 on, and Step G parts 1 to 3 (A, D and F0 done 11-20), the #2384 deploy token (Step H, after the job is built),
- **Rename PA (xian's idea 10-28):** trigger was MVP reading 0 open, which happened 10-30. Raised to Exec 11-06 (late). xian's call; no work blocked.

## Cadence

LaunchAgent `com.xian.pm-pa-cycle` (:47 at 6, 9, 12, 15, 18, 21), boot-persistent, Pard-owned. No session cron; `CronList` empty is normal. Registry row `pa` reads LaunchAgent since 09-30.

## MCP program (card priority 1)

- **No `fly` from a seat, read-only included** (ADR-084; PA's briefing; Exec `01M8FZDRED…`, 11-27). Release state comes from the deploy run, MCP `/health`, or xian through Exec.

- **MCP deploy HOLD (11-27, written 16:42):** main from `305499bbfb` would serve the wrong connector connect-required line (issue 2468: `app_mode()` is always off in the MCP app). 2468 fixed on main (`32ba51b768`) but not served: both `deploy_mcp` dispatches hung on 11-27 (issue 2472); no more dispatches until 2472 has a cause or Lead's change lands. MCP stays `c303931894` (correct line). On every promotion read, check `services/mcp/server/resources.py`'s imports from `consumer/`, not just the directory.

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
