# Canonical Ops Recipes

Copy-pasteable procedures that otherwise get reconstructed from tacit knowledge every
session (per MEM-EVAL corpus analysis #1272; filed as #1277). These are command patterns and
gotchas, not full docs — each links out to the fuller explanation where one already exists.

**Numbering a new recipe** (xian, 2026-12-01, via Exec; pattern-063's rule): no number in a draft or a handoff. Take the next free number at commit time, from a fresh `git fetch` of this file. Cross-references wait until the number exists.

---

## 1. Restarting the app server from a Claude Code shell

**Full explanation**: CLAUDE.md, Quick Reference section (search for `ANTHROPIC_API_KEY`). Don't
duplicate that reasoning here — this is just the command.

**The command** (verified current against CLAUDE.md as of this writing):

```bash
env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS \
  PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 nohup venv/bin/python main.py > /tmp/piper-server.log 2>&1 &
```

`PIPER_CREDENTIAL_STORE=db` keeps the server out of xian's login keychain (his rule, 2026-11-11: nothing we run reads it without his permission). Provider keys come from the database store, or from a key variable you put on the command line after the `env -u` flags (which strip any inherited `ANTHROPIC_API_KEY`). If a run would need the keychain, stop and ask xian through Exec.

**Why the `env -u` flags**: a Claude Code Bash shell exports `ANTHROPIC_API_KEY=` (empty) plus
`ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_CUSTOM_HEADERS` for its own use. Launching
`main.py` directly from that shell inherits the empty key, which shadows the env-var fallback in the
credential resolution order (Keychain first, then env — `services/config/llm_config_service.py:213`)
and every LLM call fails with a connection error that masquerades as a rate limit. Full diagnosis and
the Amber-specific "Keychain entries are simply absent" wrinkle: CLAUDE.md, same callout box.

**Gotcha on Amber specifically**: stripping the env vars is necessary but may not be sufficient. If
the Keychain has no `anthropic`/`openai`/`github_token` entries under service `piper-morgan` for this
seat, the server will still fail LLM calls after a clean restart — that's an unprovisioned-credential
problem, not an env-shadowing one, and this command doesn't fix it. Provision via `KeychainService`
(see Recipe 2 below for the naming convention), not the `security` CLI.

**Sanity check the server actually came up**:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8001/health
tail -f /tmp/piper-server.log
```

---

## 2. Integrations connect-flow map (Slack, GitHub, Notion)

Canonical status logic lives in one place: `services/integrations/integration_status_service.py`
(#1547) — read that file first if this table doesn't answer your question, it hoists the
already-correct internals of `GET /api/v1/integrations/health` (`web/api/routes/integrations.py`).
`KNOWN_INTEGRATIONS = ("github", "slack", "calendar", "notion")` there is the user-facing set; the
`Demo` plugin is structurally excluded.

All three below ultimately go through `KeychainService` (`services/infrastructure/keychain_service.py`,
service name `"piper-morgan"`). Its key-naming rule (`_get_key_name`, line 290): `{provider}_api_key`
unscoped, or `{username}_{provider}_api_key` when a `username` (user_id) is passed. **Verified from
source, not the CLAUDE.md summary** — CLAUDE.md's claim that KeychainService "appends `_api_key` to
account names automatically" checks out exactly.

| Integration | Auth pattern | Keychain / store naming | Env-var fast path | Code path |
|---|---|---|---|---|
| **Slack** | OAuth 2.0 app-install flow (bot token issued on install) | provider `"slack_bot"` → keychain entry `{user_id}_slack_bot_api_key` (or unscoped `slack_bot_api_key`) | `SLACK_BOT_TOKEN` | `services/integrations/slack/oauth_handler.py` (`SlackOAuthHandler`); ADR-058 |
| **GitHub** | **Two paths, checked in order**: (1) OAuth via a bound MCP connector (#1329/ADR-070 C) — a `ConnectorBindingRepository` row with `status == ConnectorStatusState.BOUND`; (2) legacy personal-access-token (PAT) fallback | connector binding has no keychain entry (DB-backed, `services/connectors/binding_repository.py`); PAT path uses provider `"github_token"` → keychain entry `{user_id}_github_token_api_key` | `GITHUB_TOKEN` or `GITHUB_ACCESS_TOKEN` | `services/mcp/consumer/connector.py` (`ConnectorStatusState`), `services/mcp/consumer/github_oauth_handler.py`; PAT validation in `services/integrations/github/token_validator.py` (`verify_github_token`) |
| **Notion** | Static internal-integration API key (**not OAuth** — no `oauth_handler.py` exists under `services/integrations/notion/`, confirmed by directory listing) | provider `"notion"`, stored via `UserAPIKeyService` (`services/security/user_api_key_service.py`, #1337) — DB metadata row (`UserAPIKey` table) + the actual secret still lands in `KeychainService` under the same `{user_id}_notion_api_key` naming (`UserAPIKeyService.store_user_key` calls `self._keychain.store_api_key(provider, api_key, username=user_id)` at line 198) | `NOTION_API_TOKEN` or `NOTION_API_KEY` | `services/integrations/notion/config_service.py` (`NotionConfigService`) |

`integration_status_service.py`'s `via` field distinguishes these at read time: `"oauth_binding"`
(GitHub connector), `"keychain"` (Slack, GitHub PAT, calendar), `"user_secret_store"` (Notion, via
`UserAPIKeyService`), `"env"` (any of them via the env-var fast path).

**How to verify a connection is actually live — not just that a key exists:**

The key-exists check (`get_config_status` in `integration_status_service.py`) only tells you
something is *configured*. To confirm the credential still *works*, hit the live-test endpoints —
each makes a real API call:

```bash
# Aggregate health (all integrations, cached where a test has already run) — requires a valid JWT
curl -s -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/integrations/health | jq

# Force a live test of one integration (actually calls the provider's API)
curl -s -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/integrations/test/slack | jq
curl -s -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/integrations/test/github | jq
curl -s -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/integrations/test/notion | jq

# All three (plus calendar) in one call
curl -s -X POST -H "Authorization: Bearer $TOKEN" http://localhost:8001/api/v1/integrations/test-all | jq
```

Both routes require an authenticated user (`Depends(get_current_user)`) — there's no anonymous
health check. What each live test actually does, per `web/api/routes/integrations.py`:

- **Slack** (`_test_slack`, line 495): `GET https://slack.com/api/auth.test` with the stored bot
  token; `data.get("ok")` is the pass/fail signal.
- **GitHub** (`_test_github`, line 537): if OAuth-bound, reports success without a network call
  (the binding *is* the health signal per #1329); otherwise `GET https://api.github.com/user` with
  the PAT — 200 = valid, else `token_invalid`.
- **Notion** (`_test_notion`, line 450): `GET https://api.notion.com/v1/users/me` with the stored
  key — 200 = valid.

GitHub also has a narrower, dependency-free PAT-only check: `verify_github_token()` in
`services/integrations/github/token_validator.py` does the same `GET /user` call and returns
`{"authenticated": bool, "username": str|None, "error": str|None}` — useful if you want to validate
a token without going through the full router. There's also a dedicated
`GET /api/v1/settings/integrations/github/oauth-status` route (`web/api/routes/settings_integrations.py:1331`)
for the connector-binding state specifically.

**What I could not verify**: I did not find a GitHub-App-installation-token pattern anywhere in
`services/integrations/github/` or `services/mcp/consumer/` — GitHub auth here is OAuth-connector-or-PAT,
not a GitHub App installation grant. If a GitHub App flow exists elsewhere in the repo, I didn't find
it in the integrations/connectors code I searched.

---

## 3. GitHub Actions scheduling debug

### Cron syntax gotchas specific to `schedule:` triggers

- Standard 5-field cron (`min hour dom month dow`), UTC only — no timezone field. Every
  `schedule:` block in this repo is written in UTC; e.g. `.github/workflows/weekly-docs-audit.yml`
  uses `7 16 * * 1` (Mondays 16:07 UTC = 9:07am PT).
- **GitHub explicitly documents scheduled runs as best-effort** — they can be delayed or dropped
  under platform load. This is a real, documented platform property, not a bug in this repo's
  config. Don't spend time debugging workflow YAML for a symptom that's actually GitHub's scheduler
  queue.
- **This repo has lived evidence of both delay and outright no-fire**, not just the general
  disclaimer:
  - Delay: `gh run list --workflow=weekly-docs-audit.yml` shows the `7 16 * * 1` cron (16:07 UTC)
    firing anywhere from 15 minutes to **5+ hours** late across recent weeks (checked 2026-09-09:
    2026-08-31 run fired at 21:26 UTC, 5h19m after schedule).
  - Outright no-fire: `docs/internal/operations/staggered-audit-calendar-2026.md` references issue
    #1713, a real incident where both `weekly-docs-audit.yml` and `monthly-housekeeping-audit.yml`
    (both scheduled for the same Monday 9am PT slot) had zero runs 4.5 hours past their scheduled
    time, while push-triggered workflows fired normally in the same window. Confirmed via the Actions
    API directly (`gh api repos/{owner}/{repo}/actions/workflows/{id}/runs`), not just `gh run list`'s
    default view.
  - Known mitigation, not a fix: moving a cron off `:00` (e.g. `weekly-docs-audit.yml`'s commit
    `94bbdb9f6` moved `0 16 * * 1` → `7 16 * * 1` to dodge the top-of-hour stampede). #1713 shows
    this reduces but does not eliminate the failure mode.
- Multiple workflows in this repo deliberately avoid `:00`/common minutes for this reason —
  `ci-liveness.yml` uses `23 14 * * 2` with an inline comment ("off the :00 stampede").

### Checking recent runs of a specific workflow

```bash
gh run list --workflow=<workflow-file>.yml --limit 10
```

Verified working invocation against this repo, e.g.:

```bash
gh run list --workflow=ci-liveness.yml --limit 5
gh run list --workflow=weekly-docs-audit.yml --limit 8
```

Output columns: `status  conclusion  name  workflow  branch  event  run-id  duration  timestamp`.
The `event` column is the fastest way to tell trigger types apart — look for `schedule` vs
`workflow_dispatch` vs `push`.

For a lower-level view (needed when `gh run list` seems to be missing something — see the #1713
incident, where the team went to the raw API to rule out a client-side filtering artifact):

```bash
gh api "repos/<owner>/<repo>/actions/workflows/<workflow_id>/runs?status=success&per_page=1" \
  --jq '.workflow_runs[0].created_at // ""'
```

(`<workflow_id>` comes from `gh api repos/<owner>/<repo>/actions/workflows | jq '.workflows[] | {id,name}'`.)

### Telling "never fired this occurrence" apart from "fired and failed"

- **Fired and failed**: shows up in `gh run list` with `conclusion: failure` (or `cancelled`,
  `timed_out`) and a `run-id` you can inspect with `gh run view <run-id> --log-failed`.
- **Never fired**: the expected occurrence is simply **absent** from `gh run list` output — there is
  no failed run to find, no error anywhere, nothing to click on in the Actions UI. This is the
  actually-dangerous case because it produces no signal by default; #1713 was only caught because
  someone happened to check `gh run list` directly 4.5 hours after the expected time. Confirm by
  checking the `event: schedule` runs specifically and comparing their timestamps against the cron
  expression — if the most recent `schedule` run is older than one full period, that occurrence
  didn't fire (or hasn't yet — check platform delay first before concluding it's a genuine miss).

### Related but distinct tool: `scripts/ci_liveness_check.sh`

This script (verified present, wired up in `.github/workflows/ci-liveness.yml`, weekly cron
`23 14 * * 2` + `workflow_dispatch`) answers a **different** question: "for every *active* workflow
in the repo, how long since its last **success**?" — a chronic-staleness detector, not a
this-occurrence-fired-or-not check. It flags a workflow if `age_days > MAX_AGE_DAYS` (default 10),
maintains an explicit `DORMANT_OK` allowlist-with-reasons for intentionally low-frequency workflows
(quarterly/monthly jobs), and fails loudly (exit 2) if the GitHub API itself doesn't answer — it
never reports "all clear" from a measurement that didn't run. Use it to catch "workflow has been
silently red/dead for weeks"; use the `gh run list` pattern above to debug "did this specific
Monday's occurrence fire."

## 4. Minting an MCP server access token (#1462 unit 1)

Same operator-mint idiom as `scripts/mint_prod_invite.sh` (fixed payload committed to git, run
inside the prod container via `fly ssh console`, never a broad remote-exec permission) — see
`docs/internal/architecture/current/mcp/server-README.md` for the full identity model and
`scripts/mint_mcp_token.py`'s docstring for the DB-resolution guard.

```bash
scripts/mint_mcp_token.sh --user-email tester@example.com --label "alpha tester — claude desktop"
#   DRY RUN by default — shows the plan, writes nothing.
scripts/mint_mcp_token.sh --user-email tester@example.com --label "alpha tester — claude desktop" --apply
#   Mints one token; the raw value prints ONCE to the terminal. Deliver it the way an invite
#   token is delivered (PM ruling 2026-07-04): NEVER a mailbox memo, GH comment, or any
#   git-tracked file — in-conversation or the gitignored roster only.
```

Optional `--expires-days N` for a time-limited token. Revoke by setting `revoked_at` on the
`mcp_access_tokens` row (no script yet — direct SQL via the same `fly ssh console` pattern until
one exists).

---

*Referenced from CLAUDE.md's Progressive Loading table. Closes #1277.*

## 5. Pushing to main under contention: `scripts/push-main.sh` is the canonical wrapper (Lead, 2026-10-14)

**Why:** every seat pushes finished units to `origin/main` from its own worktree (CLAUDE.md §Git). On a busy day a plain
`git push origin HEAD:main` is rejected non-fast-forward several times an hour, and each seat was re-typing the same recovery loop by
hand. The CIO methodology audit of 2026-10-14 (R9) found five push/commit wrappers under `scripts/` with no doc. Disposition:

| script | born | verdict |
|---|---|---|
| `push-main.sh` | 2026-08-15 (Agent 360) | **canonical.** `git push origin HEAD:main`; on a race (git's own `[rejected]` or `[remote rejected]` line naming fetch first, non-fast-forward or a ref lock) it fetches, `git merge --no-edit origin/main`, retries, bounded (`MAX_RETRIES`, default 4). Anything else, a pre-push hook refusal included, is printed in full and never retried (2574, 12-11: the old word match took a hook's "behind" for a race and re-ran the hook up to `MAX_RETRIES` times with its reason hidden). Harness: `scripts/test-push-main.sh`. **Red main (2603):** the pre-push hook refuses a code or gate push to main while a gating workflow is red on main (`scripts/main-ci-status.sh`, cached 5 minutes in the common dir); the push that fixes it sets `PIPER_RED_MAIN_FIX="<why>"`, logged. Every code push to main it sees is logged as `outcome=push-seen range=<base>..<tip>`, and `scripts/no-verify-count.py` counts the code commits on main that fall in no logged range (pushed without the hook). Like every hook it is a convention with a record, not a lock: `--no-verify` skips it, and so does a push that edits `scripts/main-ci-status.sh` itself, since the hook runs the tree's own copy. The counter's UNSEEN lines are where a bypass shows, and the count is at most the true number (a range is recorded before another gate refuses, so commits refused once and then pushed with `--no-verify` read as seen). Each Monday the counter's report, with the stop's overrides (and their reasons) and unmeasured reads, goes to HOST (HOST 01M9K6WB1W). Harness: `scripts/git-hooks/test-red-main-stop.sh`. A merge conflict stops it. Never force, never stash, never rebase, never checkout. |
| `safe-push.sh` | 2026-05-15 | retired. Its loop was stash → fetch → rebase → push: `git stash` is forbidden in the shared store (every worktree shares one stash stack) and a rebase of a shared branch is the wrong recovery; referenced only by May 2026 records. |
| `commit.sh` | 2025-10-15 | retired. `git add -u` stages every modified file, which the mailbox hook and the "stage in one call, your own files" rule forbid; referenced only by the P4 retrospective. |
| `pull.sh` | 2025-09-02 | retired. Not a pull: a hard-coded `git add` + commit message for PM-009. Never referenced. |
| `preserve.sh` | 2025-09-02 | retired. A one-off June 2025 preservation-branch recipe. Never referenced. |

The four retired files are in git history if a line of them is ever wanted.

**Code-push hold (`ops/code-push-hold.md`; CIO, HOST, Arch, Lead, 12-24).** A seat that needs main's code to stay still for a while (Lead, for a promotion's gating Tests run) pushes this file with three lines, `who:`, `why:` and `until:`, and removes it when the condition is met. Both are docs pushes, so neither starts Tests. While the file is on main, the pre-push hook refuses a push to main that touches the smoke's code paths and prints the three lines. Docs, logs, mail, `scripts/` and branch pushes still go. `PIPER_RED_MAIN_FIX` passes it, because a red main's fix never waits. `PIPER_CODE_HOLD_OVERRIDE="<why>"` passes with the seat and reason logged; tell the holder. A malformed or empty file still holds. `scripts/whats-armed.sh` flags a hold older than 3 hours. It's a courtesy hold: with no remote tip to read, the push goes on. Put no credential or person's name in an override reason, since it goes into a log other seats read (HOST). The hold judges the whole push, so one command that sends code to a branch and docs to main is held: push them separately (Arch). Harness: `scripts/git-hooks/test-code-push-hold.sh`.

**A landing that rests on a full-suite run (issue 2645, 2026-12-12):** save the run (`scripts/run-sweep.sh full -rfE > FILE`), read its verdict, then land with `scripts/push-main.sh --suite-result FILE` as its own command. It refuses (exit 2, nothing pushed) unless FILE opens with run-sweep's `run-sweep full: commit=<sha> dirty=0` line, that commit is in the history being pushed, and `scripts/check_fullsuite_backlog.py` passes FILE. A merge of main after the run is fine: the run's commit stays in the history, and the acceptance line prints how many commits were added since the run (a large number is the signal to run again). It catches a mistake, not a bypass: the stamp is a line in a file the seat holds (HOST, 2026-12-12).

**Use:** from your worktree, after committing, `scripts/push-main.sh` (or the raw command when you expect no contention; they are the
same push). Then verify on origin, whichever you used: `git fetch -q origin main && git rev-list --count origin/main..HEAD` must print
`0`. Do not decide "landed" by grepping push output for `HEAD -> main`: the rejected line carries the same text. Mail goes through
`scripts/mail-send.sh`, which has its own bounded retry; never push mailbox files with this wrapper.

**After the 2026-10-14 history rewrite:** the merge step merges the *new* `origin/main`, which is what you want. The wrapper does not
and must not merge an old branch; the pre-push guard refuses pre-rewrite history regardless.

**A retry after a lost race does not re-run the checks (2026-11-16, CIO's standing row 9u).** A code
push holds about two minutes in the pre-push hook (gates, then smoke). On 11-16 one landing passed
both and lost the race ten times, because log pushes were landing every 30 to 60 seconds. The hook
now remembers a pass:

- **The key** is the pushed commit's tree with the dated session logs (`dev/20NN/`) and `mailboxes/`
  left out. Merging another seat's log or mail push leaves it unchanged. Any other change (code,
  scripts, tests, docs, `dev/active/`) makes a new key and a full run.
- **A pass is recorded only when HEAD is the pushed commit and `git status --porcelain` is empty.**
  So push the branch you have checked out. Pushing a commit that isn't checked out runs the checks
  on the worktree instead; the hook now says so and remembers nothing.
- **It is honoured for 30 minutes**, prints `already passed on this content N min ago`, and logs
  `outcome=gates-cached` or `outcome=smoke-cached` in `piper-prepush-smoke.log`.
- **`PIPER_PREPUSH_NO_CACHE=1`** forces a full run.
- **The three lints that read dated logs and mail still run on a remembered pass** (the mailbox
  bearer lint, which reads file contents, and the mailbox and Windows filename lints; about two
  seconds, `scripts/run-push-gates.sh --logs-and-mail`). A failure blocks the push. Lead's
  condition: a seat's own log lines added after a pass must not go unread.
- **No speed-up with an untracked or modified file in the worktree.** The pass isn't recorded
  then, so the retry runs in full. That is the rule working, not the fix failing.
- **The pass file is shared by every worktree** (it is in the git common folder). A pass one seat
  records serves another seat pushing the same content.

Tested by `scripts/git-hooks/test-remembered-pass.sh <empty scratch dir> scripts/git-hooks/pre-push`
(a bare remote, a seat clone with stand-in gates and smoke, and a second clone that lands a log
while the gates run): 25 checks, the last eleven on the architecture check below.

**The architecture check (2026-11-17, Arch's ruling).** A push that touches `templates/`, `web/` or
`services/` also runs `scripts/run-push-arch-tests.sh` after the gates and before the smoke: the
architecture tests without `TestUnarmedAskSiteRatchet` and `TestChatPointersReachabilityRatchet`,
plus the completion ratchets whole (146 tests, about 45 seconds). A failure blocks the push. It has
its own remembered pass under the same key, so a retry after a lost race does not pay for it
again. The two slow classes stay in CI; the first time either is the cause of a red main it joins
this check for `services/` pushes. `templates/` is in the gates' trigger from the same change.
Before calling a served-path change validated, run both test files whole; the push check does not
replace that.

**The skip variable and this check (Lead, 2026-11-17).** `PIPER_SKIP_PUSH_GATES=1` skips the
architecture check along with the gates, and `scripts/run-push-gates.sh` run by hand does not run
it. So the old habit, "run the gates by hand, then push with the skip variable", leaves a
served-path push unchecked. Two rules:
- **Don't use the skip variable to save a retry.** The remembered pass does that: a retry whose
  only new content is other seats' dated logs or mail has the same key and pays nothing. If the
  merge brought in other seats' code, the key changes and the checks run again, which is right,
  because the content being pushed is new.
- **If you do skip** (a gate already red on main that isn't yours), run
  `scripts/run-push-gates.sh` by hand first and say so in your log with the skip. By hand it runs
  the architecture check as a fifteenth gate whenever your work not yet on `origin/main` touches
  `templates/`, `web/` or `services/` (`--arch` forces it), so "I ran the gates by hand" means all
  fifteen (Arch, 2026-11-17).

**One test reads outside the key (Arch, 2026-11-17).** `test_shadow_files_ratchet` judges every
tracked file name, including names under `dev/20NN/` and `mailboxes/`, and it is both a ratchet
and a smoke test. So on a remembered pass of the architecture check or of the smoke, the hook
still runs that one test alone (`scripts/run-push-arch-tests.sh --names-only`, about two seconds).
A backup-named file added to a dated log folder between tries blocks the push.

### A credential shape in a commit or a push: `scripts/staged_credential_scan.py` (issue 2392, CIO, 2026-11-16)

The repo is public. Two checks read for provider keys (Anthropic, OpenAI, Google), GitHub and
Fly tokens, Slack tokens and invite codes:

- **At commit** (`scripts/git-hooks/pre-commit`, installed 2026-11-16 17:00): the lines the staged
  change adds, in every folder. A hit refuses the commit and prints `path:line  shape name`,
  never the value.
- **In the push gates and CI** (`lint.yml`): every tracked text file outside `mailboxes/`, `docs/`
  and `dev/`, which `mailbox_bearer_lint.py` reads on the line above it. Inside those three it
  reads for the two shapes that lint lacks (GitHub app tokens, a bare Fly macaroon).
- **Not covered:** a baselined line (issue 2397), and a secret with no shape, such as a seat
  account's password.

If it stops you:

- **A real credential:** take it out, write the masked form `ABCD…WXYZ`, and if it was ever
  pushed tell Exec the same hour so it is rotated.
- **A made-up test value:** build it at run time from parts (`"sk-" + "ant-" + body`), so the file
  holds no matching run. Don't add a line to `.staged-credential-scan-baseline.txt`; it lists
  the 61 fixture lines that existed on 11-16 and only shrinks.
- **A false match** (it passes a run with fewer than 6 distinct characters, and a name with no
  digit and no capital): mail CIO with the path and line. There is no skip variable.

## 6. "Is it my diff or the environment?" — the `ab-a-isolation` skill (Lead, 2026-08-15; concept recorded 2026-10-14)

**Why:** a suite that fails during your work has two candidate causes, your diff or the run's environment/history, and arguing
about it costs more than measuring it. The A/B/A experiment answers in minutes: run the failing test on **A** (your tree with the
diff set aside), **B** (your tree with the diff), then **A** again. B-only failure = your diff; A/A failure = the environment; a
flip between the two A runs = run-history (order, state, a stale container). The skill `.claude/skills/ab-a-isolation/SKILL.md`
holds the exact steps. It sets the diff aside with the tagged, apply-by-SHA stash form that the shared-stash rule allows (`git stash
push -u -m <tag>` → `git stash apply <sha>` → drop by tag), never a bare `git stash` / `stash pop`. Reach for it before you touch
code to "fix" a failure you have not attributed.

## 7. Erasing a user's account on request: `scripts/erase_user.py` (#2064, 2026-10-16)

**The promise:** /privacy says "email support@pipermorgan.ai and we'll delete your account and everything in it within
14 days". **The clock:** day 0 is the date the request email arrived; erase by day 14. **Who runs it:** xian, by hand, in
an attended session (it goes through `fly ssh console`, which asks). Agents never run the `--erase` line. Count first, then
erase with the id the count printed (`--confirm` must repeat it exactly):

```bash
fly ssh console -a piper-morgan -C "python /app/scripts/erase_user.py <email-or-username>"
fly ssh console -a piper-morgan -C "python /app/scripts/erase_user.py <email-or-username> --erase --confirm <user-id-from-the-count>"
```

All flags go inside the quotes; the prod-exec deny refuses any flag after them. The count writes nothing. It lists every
planned table, upload files, ChromaDB chunks, Redis keys, the connectors to revoke, and a live-schema census, then a
pre-flight line: `pre-flight: would erase cleanly`, or `pre-flight: would refuse at <table> (<error class>; …)`. The
pre-flight runs every database delete of the plan inside a transaction and rolls it back. If it says `would refuse`, the
erase will refuse too, with `refusing: pre-flight failed at <table> …; nothing erased anywhere`, before it touches
anything. That usually means another user's row still points at this user's data (for example their to-do in this user's
project): file it for Lead, don't work around it. The erase revokes provider grants (best effort), deletes upload files
through the storage seam, then ChromaDB chunks, then the database rows in one transaction, then Redis keys, and prints the
same counts after. Every count after should be 0. If any isn't, rerun by id (it's idempotent) and tell Lead. If the census
says `UNPLANNED`, the erase refuses: file it for Lead.

**Count again, 30 minutes later.** An access token the user already holds stays valid for up to 30 minutes after the
erase (a refresh is refused once the account row is gone, so it cannot renew), and an open tab can write rows in that
window. At least 30 minutes after the erase, run the count line again **by the user id** (the email and username no longer
resolve) and expect every count to be 0:

```bash
fly ssh console -a piper-morgan -C "python /app/scripts/erase_user.py <user-id>"
```

If any count is not 0, run `--erase --confirm <user-id>` by id again and paste both outputs into the record.

**No allow line, for either form.** Both lines stay under the ask on `fly ssh console`, by xian's hand. A prefix allow on
the count line would also match the erase line, because `--erase --confirm …` rides after the same prefix as argv (Arch,
2026-10-16).

**What to record:** a private request record (designinproduct `docs/mail/`, with `-private-` in the filename, never this
repo). It holds the date received, the due date (received + 14 days), the user id, both pasted outputs, the date erased and
who ran it, and the second count's output and time. The output carries only the id and sha256 fingerprints, never the email. Logs that Fly keeps hold fingerprints
only and are out of scope (#2064).

## 8. Invite codes: one code, one account, spent at "Create Account" (Lead, 2026-10-18)

**The lesson (xian, 2026-10-18, after three seats spent memos on a spent code):** an invite code is consumed
the moment `create-user` succeeds, by one conditional `UPDATE … WHERE used_at IS NULL`
(`services/auth/invite_token_service.py`, `consume_invite_token`). It is spent **even when the wizard then
fails** (the #2078 shape: the account exists, the code is gone, step 5 shows "Setup Failed"). A code that was
used to create any account cannot be redeemed again; the wizard says "invalid or already used invite token"
at step 3.

So, before any run that needs a fresh sign-up:

1. **Assume every saved code is spent unless its owner says otherwise.** A file in `~/.piper-shared/` with a
   mint date is not evidence the code is unused; a sign-up on or after that date with no second mint means it
   is spent.
2. **One fresh mint per fresh account.** `scripts/mint_prod_invite.sh --apply` (xian's hand, or HOST's seat
   when its rule allows); the raw value prints once; save it under a `-credential-` name so the read-deny
   covers it; HOST records the masked form (first four and last four) on the roster.
3. **Record the spend.** When a code is used, the roster line gets "spent <date> on <account label>"; the
   file can then be deleted, since it holds nothing redeemable.
4. **Agents never hold a code** (PA included): a runner is xian or Web in an isolated browser context.
5. **A masked form that reaches any seat goes to HOST the same hour**, whatever the sender says about having sent it already (2026-10-17: xian told Lead "gave to HOST" in the same breath as the masked form; HOST had nothing until the next day). Relay, then confirm the roster line exists.

Verified how: `consume_invite_token` read from source on main 2026-10-18; the 10-17 sequence (mint 16:06,
sign-up 16:09 consumed it and `/setup/complete` 403'd, file saved 16:10) reconstructed by PA from Lead's log.

## 9. Local served fault run: `scripts/served_fault_run.py` (#2232, Lead, 2026-11-11)

For a failure branch that cannot be forced on alpha (Arch, 2026-10-30: no fault switch in served code,
no forced upstream failure on the host partners use). The script starts `main.py` from the tree on a
scratch database (`piper_fault_run`, local Postgres 5433, dropped afterwards), points one upstream at a
failing stub, sends the HTTP request a browser sends, and prints the reply with the server's own log
line for the branch reached. It never touches the dev database and changes no served code.

```bash
venv/bin/python scripts/served_fault_run.py                 # every row (none needs a real LLM key)
venv/bin/python scripts/served_fault_run.py --rows 2154     # one row
```

Rows today: `2125-store` (wrong-length `ENCRYPTION_MASTER_KEY`), `2125-check` (the provider unreachable:
an HTTPS proxy stub answering 502), `2154` (SELECT on `connector_configs` revoked from the app's role),
`955` (a chat turn, "forget my clear preference", with UPDATE on `users.preferences` revoked),
`2337` (the repositories route on a connected account, same revoke as `2154`).
Two rules from Arch's 11-10 ruling hold for any database row: the app connects as a non-superuser role
(the compose role `piper` is a superuser and ignores grants), and a probe proves the denial before the
request, or the row reports NOT RUN. The layer is the local server's HTTP reply: not alpha, and not the
rendered page. Evidence goes on #2231 under the row.

A chat row runs on a scripted model (Arch, decisions.log 2026-11-11 06:55): `ANTHROPIC_BASE_URL` points
the server at a local stub, and the request carries a throwaway string in `X-User-Api-Key`. Three
conditions: the stub's answers are copied from a served trace of the same phrasing and the row cites it;
the row proves the stub was the model (no key anywhere, stub hits above 0, no request to the real
provider, no unscripted request); and the row says "routing scripted from <trace>", so nobody reads it
as a check of partner phrasing. The server runs with the mirror of alpha's live router flag kept in
`scripts/inversion_phase3_deletion_gate.py`. Where no served trace exists, the row needs a real key
through Exec instead.

The page half of `2154` (`--hold-2154 FILE` keeps the failed-read state up for a browser; deleting FILE
ends it). A settings page loads its preferences only after the provider answers (status, then the
repository or channel list), and those calls use `aiohttp` at hard-coded hosts, so no local server can
reach that state by itself. The 11-11 check scripted those two answers in the browser (an init script
wrapping `fetch` for `GET …/github` and `GET …/github/repositories`) and let every other request reach
the local server, so the 503 on `…/github/preferences` was the server's own. Say "provider legs
scripted in the browser" wherever that evidence is quoted.

A row that needs a connected GitHub account (`2337`, Arch, decisions.log 2026-11-11 10:19): the
connection is seeded by calling `persist_github_connection` with a fake grant, in a child process that
has the server's environment (never SQL; say "OAuth exchange not run" on the row), and
`GITHUB_MCP_SERVER_URL` points the server at a local MCP stub whose one tool answers the fixture
payload from `tests/unit/services/mcp/consumer/test_github_repositories_1327.py`. The row proves the
stub was the source: its tool was called with `user:@me`, every request carried the seeded grant, and
the healthy read returned the stub's list before the revoke. A connected-but-degraded connector answers
502, so the 503 is the saved-selection read. `--hold-2337 FILE` holds that state for a browser, and the
page needs no scripting (the status routes answer connected from the binding). The route's
`source=connector` info line is not emitted at the served log level, so don't cite it.

The driver starts `main.py` with `--no-browser`. Without it every server start opens a tab in the
default browser of the machine it runs on (it did, on 2026-11-11, until this was added).

Limit of the outbound sink: `aiohttp.ClientSession()` ignores the proxy environment, so the sink
neither refuses nor records those calls. It covers httpx and the Anthropic SDK only.

**The boundary check's live gate: `scripts/ethics_gate_run_2364.py` (#2364, Lead, 2026-11-13).**
It sends CXO's 20 probes and the issue's six ordinary rows through `BoundaryEnforcer` as the app
builds it and prints which were declined. It needs `--provider` and `--max-usd`, takes the key
through `scripts/dev_key_binding.py`, and prints PLANNED and COST lines. The pass rule for a run is
Arch's, on the issue, set before the run.

**A floor prompt change, judged on replies: `scripts/floor_prompt_rerun.py` (issues 2470 and 2463,
Lead, 2026-11-28).** It sends a small fixed set of turns through `ConversationalFloor.respond` on
one provider, with the floor prompt at a baseline ref (`old`) and on the tree (`new`), and writes
every reply whole for CXO and Arch to judge. `--manifest-extra FILE` adds a `candidate` arm with a
proposed sentence that is not in the tree, and `--dry-run` prints the prompt sizes and the cost
ceiling without a call. Same binder, cap and PLANNED and COST lines. Its layer is the floor on a
hand-built context: not the router, not GitHub, not a browser. Its flags are a first read only.

**The self-host guide's keyed steps: `scripts/guide_keyed_steps_run.py` (#2404, Lead, 2026-11-18).**
The same scratch-database shape, for guide steps 6 to 9 and "Check it works". It prints the guide's
expected line, the line seen and the layer for each step. `--stub` seeds a made-up key and spends
nothing. `--real` reads `PIPER_SEAT_ANTHROPIC_KEY` only, after ADR-084 Step A, and prints PLANNED
before any model call and COST from the server's `llm_usage` lines. Three things it does that the
fault run doesn't:
- Every process gets `PYTHON_DOTENV_DISABLED=1`, so no `.env` is read.
- The server runs in a run folder that links the tree's entries except `data` and `.env`. In Lead's
  worktree `data/chromadb` is the shared Chroma container's volume, and the app's in-process Chroma
  client writes `./data/chromadb`.
- Redis gets database 14 with an owner marker, and the keys it wrote are deleted by name.

The key is seeded through `KeychainService().store_api_key`, step 5's own call.

## 10. A step only xian can run because he holds the secrets: one command with hidden prompts (CIO, 2026-11-11, #2341)

xian, 11-11, running #2174's refresh check by hand: "I find this process super tedious and wish we could
script it all somehow so I'm not a human copy/paste machine." So a seat that needs xian to run something
with secrets only he holds (a GitHub App's client secret, a refresh token, a Fly secret, a provider key)
gives him one command instead of a list of steps with placeholders to edit. The rules for that command:

1. **It asks for each secret once, with the input hidden:** `getpass` in Python, `read -rs` in a shell
   script. It never reads them from his keychain. He types them; the keychain stays off-limits (his
   ruling of 11-11).
2. **No secret goes in argv, which `ps` shows.** It is never echoed, logged, written to a file or saved
   in shell history. A child process gets a secret through its environment or stdin.
3. **It does every step itself,** including starting and stopping helpers such as `fly proxy`, and it
   stops them on every path, failures included. If a step fails, it prints the error and stops before
   the next one. **"Every path" includes the window closing and a kill** (CIO, 2026-11-18, reading
   #2157's drill): `try/finally` runs on an exception and on Ctrl-C, but not on SIGHUP or SIGTERM, which
   end Python without it. A script that makes something outside the machine (an app, a database, a copy
   of data) sets handlers for both that raise KeyboardInterrupt, and its output tolerates a closed
   terminal (an OSError on a write), so cleanup finishes. A test raises an interrupt mid-run and checks
   that cleanup ran.
4. **It prints one marked block to paste back,** and nothing secret is in that block. If any step ever
   prints a value the run holds, that value is replaced with `[hidden]`.
5. **If the procedure replaces a secret** (a GitHub refresh replaces the refresh token), the script
   shows the new one once, only when he answers yes, and outside the block.
6. **Unit tests pin rules 2 to 4:** no secret in argv or in the block, helpers stopped on every path
   (an interrupt included), and a failed first step stops the run. A credential sent to a local helper
   (a `fly proxy` port) goes only after a check that the helper is the one listening: the port was free
   before it started, and its process is still running. xian's first run is the served check, and no seat can stand in
   for it.
7. **The seat that needs the result writes the script.** The issue or memo that asks xian gives him the
   one command line, and never asks him to paste a secret into a session, memo, issue or chat.
8. **He runs it in a real terminal, and the script refuses without one.** Its first line of work checks
   `sys.stdin.isatty()` (in a shell, `[ -t 0 ]`) and, if that is false, stops before any check or prompt
   with: "run this in a real terminal (Terminal.app), not through Claude Code's ! prefix". The command
   line given to him says "in Terminal". Why: the `!` prefix has no terminal, so `getpass` can't hide
   the input and warns that it "may be echoed". On 11-12 xian's first run of the second instance went
   through `!`. The first prompt got end-of-input and the run stopped with nothing typed and nothing set
   (Exec 01M78T4M9N). That was safe only by luck: a prompt that might echo must never be reached. The
   `!` prefix is still right for commands that take no secret.

First instance: `scripts/github_app_refresh_check.py` (Lead, #2341, ADR-081 D3's refresh check).
Second: `scripts/github_app_cutover_sitting.py` (Lead, #2343), section 11's sitting; retired in issue
2503 (2026-12-04). The one that remains is `scripts/redis_password_rotate.py` (section 12), which keeps
the shared helpers in `scripts/fly_sitting_helpers.py`. It sets Fly secrets through `fly secrets import`
on standard input.

This rule does not cover how a provider key reaches a seat for its own runs. That is open with xian
through Exec (Arch, decisions.log 2026-11-11 18:43, #2340).

**The same rule for readers' pages (CIO, 2026-11-12).** Once local running became a supported path
(xian via Exec 01M796NKZZ), no page a user, tester or developer follows may tell them to put a secret in
an `export NAME=value` line or in `security add-generic-password ... -w <value>`. Both leave it in shell
history. Pages point to a hidden prompt instead: `scripts/local_key_setup.py` (section 13) for provider
keys, or `read -rs NAME` in a shell. `scripts/key_in_docs_lint.py` checks tracked Markdown outside
`docs/internal/`, `dev/`, `mailboxes/` and archives. Whether it runs in CI and the push gates is Lead's call.

## 11. The GitHub App cutover sitting (RETIRED, issue 2503, 2026-12-04) and setting the App's values

**Retired.** The cutover moved stored GitHub connections off the classic OAuth App (ADR-081 D3). xian's
dry run on 2026-12-04 found `seen 0` classic grants on beta, so the data step and the sitting that ran it
are deleted: `scripts/github_app_cutover.py`, `scripts/github_app_cutover_sitting.py` and
`services/connectors/github_app_cutover.py`. The classic client's code path is gone too: nothing reads
`GITHUB_OAUTH_CLIENT_ID` or `GITHUB_OAUTH_CLIENT_SECRET` any more. Removing the two Fly secrets is the
owner's hand (`fly secrets unset`), and nothing depends on them. A stored grant with no App marker (a
restored backup, a self-hosted copy that never ran the cutover) is not revoked at GitHub: Disconnect
deletes Piper's copy, makes no call to GitHub, and says the access may stay valid there.

What stays from the sitting is how the App's values are set (by hand; the older steps used one command):

3. **Set the values.** On the main app (`piper-morgan`): `GITHUB_APP_CLIENT_ID`,
   `GITHUB_APP_CLIENT_SECRET`, `GITHUB_APP_SLUG`. On the MCP app (`piper-morgan-mcp`):
   `GITHUB_APP_SLUG` only (CXO, 08:28). The client ID and secret never go on the MCP app (Arch, PA;
   the note is in `fly.mcp.toml`). One alone on the main app leaves App mode off, and the startup log
   names the missing one. The client secret must not be typed into a command line or pasted into a
   session. The form that keeps it off the command line is `fly secrets import -a <app>`,
   which reads `NAME=VALUE` lines from standard input.
5. **Check it took.** The main app's startup log reads "GitHub connect mode: GitHub App". With the
   App's values unset, connect is offered through the personal token only (ADR-081 D4).

## 12. Rotating the hosted Redis password: `scripts/redis_password_rotate.py` (#2335, Lead, 2026-11-12)

Its terminal helpers (the step runner, the health read, the output scrub) live in `scripts/fly_sitting_helpers.py` since issue 2503 retired the cutover sitting they were written in.

xian ruled the rotation on 11-12 as a precaution: Fly keeps 7 days of logs, so whether the old startup
line ever wrote the password there cannot be shown. One command, run by xian in Terminal from a clean
worktree where `fly` is signed in (section 10, rule 8):

```
python3 scripts/redis_password_rotate.py
```

Nobody types or sees the password. The command reads the new address from `fly redis status` and
hands it to `fly secrets import` on standard input.

- **Which Redis:** Fly's own (Upstash behind Fly; `fly.toml` says `REDIS_URL` comes from
  `fly redis create`). The command lists the databases and stops if there is more than one, until
  `--redis NAME` says which.
- **Which apps:** it reads the secret names of `piper-morgan` and `piper-morgan-mcp` and sets the
  new address only on those that hold `REDIS_URL`. Staging has its own database and is not touched
  unless named (the docstring gives the line).
- **The cost:** from the reset until the main app restarts, about a minute, every page on beta
  answers 503 `capacity_check_unavailable`, because the usage cap refuses without Redis (ADR-076
  D4). Run it when beta's `/health` shows `chat_turns_last_30m.quiet: true`.
- **It stops before the reset** if it cannot read an address with a password from
  `fly redis status`. What that command prints is not in Fly's published pages, so this check is
  what keeps a surprise there from costing anything.
- **Whether the reset happened is decided by what changed,** not by `fly redis reset`'s exit code:
  the command reads the address again and compares passwords. A reset that failed without changing
  anything is reported as "nothing was changed" (HOST, CIO, 2026-11-12).
- **If it stops after the reset,** it says so and gives `--after-reset`, which skips the reset and
  sets the new address. That mode cannot compare passwords, so its result line says
  "change of password NOT verified by this run".
- **Two addresses:** if `fly redis status` shows more than one address with a password, the command
  stops before the reset and will not pick one. Every address it sees is scrubbed from its output.
- **If the reset empties Redis,** nothing a person owns is lost: the restart that follows refills
  the revoked-token list from the database, which is its record (Arch's question, 2026-11-12).
- **How the old password is shown dead:** the reset is what kills it, and the command checks the new
  address carries a different password. Nobody types the old one to test it.
- **Served confirmation:** the command waits for a restart, then asks `/login` and expects anything
  but 503. A seat can repeat that read: beta `/health` healthy with a small `uptime_seconds`, and
  `/login` answering 200.
- **Other copies:** a local `.env` that was ever pointed at the hosted Redis is xian's to check. No
  GitHub Actions secret holds it (HOST's grep of `.github/`).

Not run against the hosts by any seat; xian's first run is the check.

## 13. Running Piper locally from a clean clone: the tested steps and `scripts/local_key_setup.py` (#2351, Lead, 2026-11-12)

Local running is a supported path for a person outside the team (xian, 2026-11-12). These are the
steps as run from a fresh clone and a fresh virtual environment. Docs' page for an outside reader is
`docs/installation/self-host-guide.md`; this section is the tested list it draws on.

1. `git clone https://github.com/mediajunkie/piper-morgan-product.git` and `cd` into it.
2. `python3.12 -m venv venv`, then `source venv/bin/activate`, then `pip install -r requirements.txt`.
3. `docker compose up -d postgres redis chromadb` (Postgres 5433, Redis 6379, ChromaDB 8000). Name the
   three services: the bare `docker compose up -d` also builds and starts the app container on 8001
   (the port `python main.py` needs in step 6), Traefik on 80, Temporal and the GitHub connector
   (Docs' run-check from a fresh clone, 2026-11-16).
4. `alembic upgrade head`.
5. `python scripts/local_key_setup.py`, in a terminal. It asks which provider and then for the key,
   with the input hidden. On its first run it also creates the three local settings in the
   git-ignored `.env`: `ENCRYPTION_MASTER_KEY`, `JWT_SECRET_KEY` and `PIPER_CREDENTIAL_STORE=db`.
   It never replaces one that is there. The key goes encrypted into the `secure_credentials` table.
6. `python main.py`. It prints the setup address (`http://localhost:8001/setup`).
7. On the setup page: Check System, then on "Connect Your AI" choose the provider and press
   **Use saved key** (the key stored in step 5).
8. "Create Your Account" asks for an invite code. On your own install you make one:
   `python scripts/mint_invite_tokens.py 1 --apply` prints it. Paste it, choose a username and password.
9. Skip or add a project. "Setup Complete" says you are signed in; Open Piper.

Rules the helper holds: it refuses without a terminal, a key is never a command-line argument or an
environment variable, nothing is printed but plain status lines, it does not contact the provider,
and it stops if `PIPER_CREDENTIAL_STORE` is set to anything but `db`. `--list` shows which providers
have a key; `--remove <provider>` deletes one.

Keep `.env`: its encryption key is the only thing that can read the stored keys.

Not covered by the run of 2026-11-12: fresh Docker services (the run used a scratch database in a
Postgres container that was already up), a chat that answers (that needs a real provider key),
Windows and Linux, and updating an existing install. The run cloned from a local copy of the
repository, and started the server with `--no-browser` on a free port instead of 8001.

Two things a newcomer meets that are product questions, not steps: the account step needs an invite
code on a private install (step 8), and the setup page called the database store "Keychain" until CXO's wording of 2026-11-12 ("Use saved key").

**Where `.env` is read (#2403, 2026-11-18).** Only by entry points: `main.py`, `alembic/env.py`,
`scripts/local_key_setup.py` and `scripts/mint_invite_tokens.py` (each inside the run, never on
import), and `cli/commands/publish.py` when run directly. No module under `services/` or `web/`
loads it, and nothing a pytest run imports loads it on import (`TestNoDotenvLoadOnImport`). So a
**pytest run's environment is the shell's plus what `tests/conftest.py` sets**, the same in a
worktree with a `.env` as in CI without one. A test that needs a variable sets it (`monkeypatch.setenv`).
A variable already set in the shell always wins over the file.

**The first account owns the saved key (#2405, 2026-11-18).** The key stored at step 5 is copied into
the account's own key row when the first account on the install finishes setup with "Use saved
key". A later account on the same install is told the saved key is the first account's and pastes
its own. On a hosted deployment nothing is copied.

## 14. Amber's shared local database: who runs a new migration (CIO, 2026-11-13)

Every seat on Amber, and xian's own local runs, share one local database: `piper_morgan` in the
`piper-postgres` container on port 5433. A migration that lands on main doesn't reach it on its
own. On 11-13 it sat one migration behind (`t1680flags` against head `u2342reason`) for a day, so
a test that reads the new column through the real schema would have failed on Amber and passed in CI
(Lead's find).

The rule:
1. **The seat whose push adds a migration to main runs `alembic upgrade head` against Amber's
   database in the same unit, after the push lands.** It runs from that seat's own worktree and
   environment with `PIPER_CREDENTIAL_STORE` unset or `=db`, never `=keychain`.
   Migrating just before the push is also allowed (11-14, Lead and Arch: it closes the window
   where a seat that pulls sees test failures). In that case, if the push doesn't land with the
   migration file unchanged, the seat runs `alembic downgrade <previous head>` before editing the
   file. Until main has the file, that seat is the only one that can undo the stamp, and every
   other seat's `alembic upgrade head` fails on an unknown revision.
2. **It checks by reading back:** `select version_num from alembic_version` in the container equals
   `alembic heads`. Quote both in the log.
3. **Additive migrations only** (add a table, column or index). A migration that drops, renames or
   rewrites data goes to xian through Exec first, because his own local data lives in this database.
   Name the downgrade in that mail.
4. **Found behind with no owner:** whoever finds it mails CIO the two readings. An additive gap is
   run by the finder; a destructive one follows point 3.
5. **A migration lands from a green branch** (2603, Q4 option A; xian 12-10 via Exec, as CIO and Arch
   recommended). Main's gates run after a push lands, and a migration is the one change a later revert
   doesn't undo on a database that already ran it. So:
   - push the commit that adds or edits `alembic/versions/` to a branch (`<seat>/migration-<revision>`)
     and open a **draft** pull request to main. The Tests workflow runs on `pull_request`, not on a
     branch push, so the draft is what makes the branch's CI run;
   - land that same commit on main only once the pull request's Tests run is green. Then close the
     pull request; the push to main is the landing, and point 1 follows. "That same commit" means the
     pushed tip is the tested one: a seat that merges main in after the green run has a new tip, and
     re-runs the draft pull request before landing (HOST 01M9K8CER2);
   - **when main has moved since the green run** (it always has during the day: a run takes about half an
     hour and main moves about once a minute), merge main in and push the merge. The hook passes a tip with
     no run of its own only when it is exactly "main plus the tested commit's own changes" (2026-12-12,
     2651's landing; Arch 01M9PFN720, HOST 01M9PFN6ZK and 01M9PFPQVQ). With T the tested commit, M the
     main tip being replaced, P the pushed tip and B the merge-base of T and M:
     1. T is under P, its newest completed Tests run is a success, and the run names T's own sha;
     2. every path that differs between M and P is one T changed since B; every path T changed is, in P,
        exactly what T has; and main changed none of those paths since B;
     3. `alembic/` is the same in T and P, so main gained no migration after T;
     4. no file under `scripts/git-hooks/` or `.github/workflows/`, and not `scripts/check_custody_trailer.py`,
        differs between T and P.
     Anything else is refused, naming the path and the rule; the way through is then a fresh run on the
     merged tip. A completed run on P itself that failed is refused without looking for T. Each use is
     logged as `outcome=migration-green-ancestor tested=<T> run=<id> tip=<P> merged=<commits on top>`,
     and a refusal as `migration-ancestor-refused`;
   - main never takes the migration first and is fixed after. The promotion gate is the backstop.
   Arch ruled on 12-11 (01M9K6NWP3) that no ruleset can enforce it here: both rulesets carry only
   `deletion` and `non_fast_forward`, and a required status check can't be scoped to `alembic/`. So the
   pre-push hook enforces it (2624): a push to main that adds or edits `alembic/versions/` is refused
   unless the newest completed Tests run for the pushed tip is a success (`gh run list --workflow test.yml --commit <tip> --status completed --limit 1`). A run still in progress isn't counted: with no completed run the push refuses, and with an earlier green one it passes (HOST 01M9K8E3QT). It
   fails closed: if the runs can't be read, the migration waits. There is no override variable; a
   `--no-verify` push is the only way past, and `scripts/no-verify-count.py` counts it. Logged as
   `outcome=migration-green`, `migration-green-ancestor`, `migration-refused`, `migration-ancestor-refused` or `migration-unreadable-refused`.

**Tests do not use this database (xian approved a second test database on 2026-12-04; Arch, HOST and CIO
ruled the shape, and Arch ruled the same day that tests never default to a database a person uses).** A
full suite deletes every account in the database it points at. Two test databases live in the same
`piper-postgres` server, each with its own role that has no superuser, create-database or create-role
right and no access to `piper_morgan`:

| | database | settings file | Redis index | port for a server a test starts |
|---|---|---|---|---|
| suite 1 | `piper_morgan_suite1` | `~/.piper-shared/test-db-1.env` | 2 | 8012 |
| suite 2 | `piper_morgan_suite2` | `~/.piper-shared/test-db-2.env` | 1 | 8011 |

- **A plain test run uses suite 1 by itself.** When neither `POSTGRES_DB` nor `DATABASE_URL` is set,
  `tests/conftest.py` loads suite 1's settings file before anything connects. Nothing to type.
- **A second suite beside it uses suite 2:**

```bash
set -a; . ~/.piper-shared/test-db-2.env; set +a
python -m pytest tests/ -m "not llm" -q
```

- **`piper_morgan` is refused for tests** unless the run sets `PIPER_TESTS_MAIN_DATABASE=deliberate`. CI
  sets it: its database is a throwaway service container that carries that name. A seat sets it only when
  it means to run tests on the shared database, which deletes every account in it.
- **Any other database, or one that is not on this machine, is refused** whatever its name. The guard
  checks the address the application would connect to, `DATABASE_URL` included.
- **`scripts/ensure-test-db.sh 1` (or `2`)** makes a database, migrates it and verifies it; run it again at
  any time, it changes nothing that is already right. `--check` only verifies; `--recreate` wipes.
- **The password in a settings file is a fixture, not a credential** (HOST's ruling). What protects
  anything is the role's limits, which the script checks every run and
  `tests/unit/scripts/test_ensure_test_db.py` pins. If a role ever gains reach, the ruling is void and goes
  back to HOST.
- **Migrations:** the seat whose push adds a migration runs `alembic upgrade head` against `piper_morgan`
  as point 1 says, and then `scripts/ensure-test-db.sh 1` and `scripts/ensure-test-db.sh 2`. A test
  database left behind fails its own check, and a suite on it fails on the missing column.
- **Pushing a migration branch (point 5) before main has the migration** (Lead, 12-24, 2813's branch): the
  pre-push smoke set runs on suite 1, which the branch's migration has not reached, so a test that needs
  the new schema fails and the push is refused. Migrate suite 2 to the branch's head, select it for the
  push (`set -a; . ~/.piper-shared/test-db-2.env; set +a`, then push from that shell), and then put it
  back at once: `alembic downgrade <main's head>` on suite 2, and `scripts/ensure-test-db.sh --check 2`
  reads READY. Quote the three in the log. While suite 2 stands at an unlanded revision, any other
  seat's suite on it fails on an unknown revision, so the window stays as short as the push.
- **On a machine with no test database** (the settings file is missing), a plain test run stops and says
  so. Run `scripts/ensure-test-db.sh 1` once; it needs the local `piper-postgres` container.
- **A new test must not spell out a database address.** Build it with `tests.db_url.local_db_url()`;
  `tests/unit/test_no_literal_database_url.py` fails otherwise.

Concept: the shared database is a consumer of every migration, and nobody had been named to deliver
to it (methodology-30's emission is not delivery, at the environment layer).

**The same rule for a `requirements.txt` change (11-14, #2370).** Each seat's worktree has its own
venv, and a changed pin doesn't reach any of them on its own. The seat whose push changes a pin
says so in its landing mail to every seat: what changed, and "run `pip install -r requirements.txt`
in your worktree's venv before your next test run". Until a seat does, its local runs differ from CI.

**And the shared pytest environment (added 11-15, found the day after #2370).** The pre-push smoke
runs in one shared environment keyed on a hash of `requirements.txt`
(`scripts/ensure-pytest-env.sh`). Any change to that file makes a new key with no environment
behind it, and the hook then prints "Pushing UNCHECKED" and lets the push through. After #2370
landed at 07:59 on 11-15, 13 code pushes went that way before anyone looked (the hook's log,
`piper-prepush-smoke.log`, `outcome=unchecked`). So the seat whose push changes `requirements.txt`
also asks Pard, in the same hour, to rebuild it, and names it in the landing mail. Building it is
Pard's step, not a seat's. Two checks show the gap: `scripts/whats-armed.sh` (`NOT ARMED … pytest
env`), which every seat's START runs, and Pard's cycle-check arm `pm-pytest-env` (added 11-15),
which fails within about two hours of a pin change whether or not anyone asked. `--build` now
installs in a staging folder and moves it into place only after `pip check` passes (Pard's finding,
11-15: the old form made the environment look ready while pip was still installing, and reported a
failed install as success).

**Seat rule (11-16, Arch's ruling on issue 2386, placed by CIO): no seat runs `docker compose up`
against Amber's shared stack from its worktree or from a clone.** To bring the shared data services
back after a reboot, start the containers that exist: `docker start piper-postgres piper-redis
piper-chromadb`. That recreates nothing and doesn't depend on the folder you're in. Why: compose
binds Redis and Chroma to `./data/…` in the folder `up` ran from, and the running containers were
made from Lead's worktrees (`docker inspect`, label `com.docker.compose.project.working_dir`, read
11-16: `piper-postgres` from `lead-2083b`, `piper-redis` and `piper-chromadb` from `lead`). An `up`
from another folder recreates them on that folder's empty data. Measured 11-16 on a throwaway
stack (Lead's 2386 run, 12:06): the same stack name brought up from a second folder left Postgres
running and shared, and re-created Redis and Chroma with new container IDs bound to the second
folder's empty `./data/`. The first copy's files stay on disk; the running services stop
pointing at them. Nobody runs it against the shared stack. If a container is gone and has to
be made again, that goes to xian through Exec.

**A local server started from Lead's worktree writes into the shared Chroma's files (Lead's
finding, 2026-11-18, issue 2404).** The `piper-chromadb` container's volume is
`~/Development/piper-morgan-worktrees/lead/data/chromadb` (`docker inspect`, read 11-18). The
app's own Chroma client is in-process (`chromadb.PersistentClient` at `./data/chromadb`, relative
to the server's folder, in `services/knowledge_graph/ingestion.py`). So any `python main.py`
started from Lead's worktree that reaches that client opens the same files the container serves,
from a second process. The same holds for `data/preferences`. **Start a local server from another
folder, or from a run folder whose `data` is its own** (as `scripts/guide_keyed_steps_run.py`
does: every top-level entry linked except `data` and `.env`). Issue 2387 moves the shared data
out of the worktree, which ends this case. Once 2386 lands, a seat's own stack sets
`PIPER_STACK` and its own ports; until then it uses an override as below.

**A seat's own stack, now that `PIPER_STACK` is on main (issue 2386, 433a8c6b33).** The rule above
is about the shared stack. A seat may run compose for a stack of its own on these conditions (Arch's
and CIO's, 11-16, first used for the 2386 two-stack run):

1. Every command carries `-p <project>`, `-f <file>` and `--project-directory <folder>`. Nothing
   relies on the folder you are in. The folder is a throwaway one holding only the compose file and
   an `.env` with `PIPER_STACK` and the three ports; never a copy of another `.env`.
2. A guard runs first and refuses unless the rendered config has a project name that isn't the
   default, no container, network or volume name starting `piper`, no name equal to a running
   container's, every bind path inside the throwaway folder, and ports that are free and aren't
   5433, 6379, 8000, 8001, 8082 or 80.
3. `up -d --pull never`, and only the services you need.
4. **No `down -v` on Amber, ever.** Tear down with `down`, then `docker volume rm` each throwaway
   volume by its literal name after `docker volume inspect` shows the throwaway project's label.
5. Record the three shared containers' IDs, mounts and start times and the shared volume's creation
   time before and after. Any change fails the run and goes to CIO and Arch at once.
6. Afterwards `docker ps -a`, `docker volume ls` and `docker network ls`, filtered on your stack
   name, return nothing.
7. If auto mode refuses a step, stop there and say what is still up. An idle throwaway stack is
   safe to leave; a rephrased teardown is not.

**Rendering a compose file prints a key (Lead's finding, Arch's rule, 11-16).** `docker compose
config` fills variables from the `.env` in its project folder, and the app service passes
`ENCRYPTION_MASTER_KEY` through, so a render run in a worktree or checkout prints that key. Render
with `--project-directory` pointing at an empty folder and under `env -i`, never in a worktree.

**One script still runs compose itself, and no seat runs it on Amber (Lead's list, Arch's ruling
on issue 2386, 11-16).** Running it breaks the rule above without typing a compose command.

| Script | What it does |
|---|---|
| `scripts/alpha-setup.sh` | the bare `docker-compose up -d` |

Four others were on this list until 11-16. `scripts/stop.sh`, `scripts/start.sh` and
`scripts/db_migrate_to_volume.sh` are retired (deleted; no caller). `scripts/run_tests.sh` no
longer starts services in any mode: it tests the database port (`POSTGRES_PORT`, default 5433) and
stops with a message when the port is closed. Its `full` and `coverage` modes still run the whole
tree with coverage, which is slow; that is a cost, not a hazard to the shared stack.

Never run `docker compose down` here either, and never `down -v`, which deletes the Postgres volume.

**A second clone on Amber shares this database unless you override it (Docs' run-check, 11-16).**
`docker-compose.yml` pins the project name (`piper-morgan-stable`), the container names and the
volume (`piper_postgres_data_v1`). So `docker compose up` or `alembic upgrade head` run from a
fresh clone on a machine that already runs Piper acts on the same Postgres and the same data,
which here holds xian's. A seat that tests the self-host guide or anything else from a clone on
Amber first writes an uncommitted `docker-compose.override.yml` in the clone with its own project
name, container names, ports and volume, reads `docker compose config` to see they took, sets
`POSTGRES_PORT` to its own port for alembic and the scripts, and removes its containers and volume
when done. Docs' 11-16 run used project `guidecheck`, Postgres 5434, Redis 6380 and Chroma 8010.
On a fresh machine none of this applies.

## 15. A served check: the ask, the run, the report (CIO, 2026-12-01, issue 2486)

A served check is one turn (or a short conversation) run against beta on a test account, to see what a person
actually gets. It's the layer above a unit test and a curl 200. Seats ask PA or Web for one; any seat may run one.
xian accepted this as a recipe on 12-01 (skill review 2486). Before that it lived in three memories, and the misses
in November were lapses against them.

**Asking for one (the requester):**
1. Confirm the path is live on beta before asking: the router's live set, any held flip in `decisions.log`, or the
   route stamp of a served turn. If the path is held, don't ask. (11-07: a held resolver made a check unpassable.)
2. Check the sentence off beta first, where you can: the pre-classifier locally, then six runs through
   `scripts/inversion_router_control.py` (about one cent a phrase; PLANNED and ACTUAL to Exec). Name what you ran,
   so "unknown" means "not measurable off beta". (11-27: five served turns spent on sentences nobody had checked.)
3. Give the exact words, and the conversation state the turn needs (which turns come first), not only the sentence.

**Running it (the checker):**
1. Send the requester's exact words first. A reworded ask is extra coverage, never a substitute. (11-07: a
   rewording routed elsewhere and reported PASS; the exact words failed 2 of 2.)
2. Log the driver invocation in full: the script, its arguments, and how the credential reached it (a file path, a
   key=value read, a prompt). Never the credential itself. A check is only as reproducible as this line. (11-10: the
   lane went down for a day because nobody had logged how 11-09's sign-in got its credential.)
3. Keep the whole reply. Print the full PIPER block; never judge from a `sed -n`, `head` or trimmed print. (11-07: a
   cut print hid the 📅 line, and a ruling was withdrawn.)

**Reporting it:**
- Quote the requester's words and the whole reply.
- Name the account and the base it builds: a tester account gets `NEUTRAL_DEFAULT_CONTEXT`; xian's account gets his
  `PIPER.md`. A run on xian's base says so. (11-28: reruns on his 7,671-character base missed what testers saw on the
  830-character default.)
- Name the layer checked (served turn, route stamp, rendered page) and the build beta served (its sha).
- `Verified how:` with the denominator: N of M turns, which phrasings.
- A verdict that proves wrong is corrected on the issue and by mail in the same hour.

Memories behind it: `feedback_served_check_requesters_exact_words_untrimmed_replies`,
`feedback_confirm_path_is_live_before_asking_for_served_check`, `feedback_prompt_measurements_name_the_account_base`.

## 16. Forced-state render on a scratch server (Lead with CXO, 2026-12-01, skill review issue 2486)

For a page state CXO has to judge that beta can't be put into: an outage screen, a rate-limit or
at-capacity screen, a form's error lines, a settings card on an install without the GitHub App. The
state is forced on a local server by its real cause (a stopped dependency, a low limit, a missing
setting), and the page is read in a browser. It is a local render: not beta, and not a served check.

**Three renders this is drawn from.**
- **The 2431 kinds (11-24):** outage, 429 and at-capacity, with no stubs. Redis closed for the
  outage, the rate limit set to 25, the session cap set to 0, two made-up accounts on scratch database
  `t2431_render`. Each showed its page on a page load, and the sentence in the Integrations toast and
  the chat bubble on a background request.
- **The reset page (11-24):** each error line shown in the page's error box by submitting the form
  with a value that earns it.
- **2261's App-off card (11-27):** a server with no GitHub App values and no classic values, scratch
  database `piper_fault_run`, a made-up account. The settings page showed no Connect button, the card
  line and the token form; the connect route answered 503.

**Steps.**
1. Start from the tree that has the change (a side tree for an unlanded branch). One heavy job at a
   time on Amber: not while a full suite runs.
2. Scratch database, never the shared one: reuse `prepare_scratch_db()` and `Server` from
   `scripts/served_fault_run.py` (recipe 9) in a small driver kept in the scratchpad, or the run
   folder shape of `scripts/guide_keyed_steps_run.py` when the server would write under `data/`.
   `PIPER_CREDENTIAL_STORE=db`, `--no-browser`, the inherited Anthropic variables stripped, and
   `PYTHON_DOTENV_DISABLED=1` so no `.env` is read.
3. Force the state by its cause, in the server's environment or its dependencies: leave a setting
   out, set a limit low, close a dependency. No fault switch in served code and no edited template.
   If a state needs a stub or a scripted browser answer, say so wherever the render is quoted
   ("provider legs scripted in the browser"). A scripted answer is not a model reply: CXO does
   not judge any wording that came from one as Piper's voice.
4. Accounts are made up, created through the app's own sign-up route. Sign-in needs Redis: for a
   Redis-down state, sign in on a normal start, then restart the same scratch server with Redis
   closed, keeping its secrets in a mode-0600 scratch file that is deleted after.
5. Open the page through the browser tool in an isolated context. Take the screenshot and copy the
   visible sentences whole. Read a page load and a background request separately: they can show
   different things for the same failure. Note the viewport width, and take one narrow-width capture
   when the state shows a button row or a toast: wrapped buttons and truncated lines are copy
   defects too.
6. Clean up and say so: server stopped, scratch database dropped, secrets and flag files deleted,
   browser pages closed, `scripts/browser_keychain_check.py` OK. Name anything left in a shared
   service (on 11-24: rate keys in the shared local Redis with a 60-second expiry, and the shared
   session gauge not cleared).

**What goes to CXO with the render.**
- The commit and tree, the cause used to force each state, and the accounts (made up).
- **What the person did to reach each state:** signed in or out, which page they came from, what
  they typed or pressed. A sentence can only be judged with the situation it appears in.
- Each state as a screenshot plus its sentences quoted whole, page load and background request
  named separately, with the viewport width.
- **What was not rendered, and why.** On 11-24 the session-check page was unreachable without Redis
  failing first, and at-capacity on an already loaded page was not rendered; both were said.
- Which sentences are the page's own client-side text and which are the route's. On the reset page
  the mismatch line shown was the page's, not the route's, and that changed what CXO judged.
- The layer, in these words: "local render on a scratch server". CXO judges the words and the state
  from it. It does not tick a served row; a served row still needs Web's read on beta after the
  promotion, or a named reason the state can't be reached there. A local render can be cited for
  the words and the layout, never for "it works on beta".

## 17. Rolling beta back: `.github/workflows/fly-rollback.yml` (issue 2577, Lead, 2026-12-11)

Puts a build beta **served before** back on beta, without a revert commit. Dispatch it from main. **A dry run may go under the standing grant. A real rollback needs xian's word each time, written into the dispatch note** (HOST, 12-11), because a rollback can reverse a fix. Its own workflow, because `fly-deploy.yml` takes no free-text input (HOST's bound). It shares the promotion's concurrency group, so the two never overlap.

1. **Dry run first (the default):** `gh workflow run fly-rollback.yml -R mediajunkie/piper-morgan-product --ref main -f rollback_to_sha=<40-hex sha>`. It resolves the image and runs every refusal, then stops. Read its notice line.
2. **Then for real:** the same with `-f rollback_dry_run=false` (and `-f quiet_override=true` only on xian's word).

**The real deploy waits for xian's approval (HOST and Arch, 12-12).** The workflow has two jobs. `rollback-alpha` runs every check in the `alpha` environment and deploys nothing; a dry run ends there. `rollback-deploy` runs only when `rollback_dry_run` is false, in the `beta-rollback` environment, whose only required reviewer is xian: the run stops at GitHub's "Review deployments" until he approves it, and the run records who approved. That environment holds its own Fly deploy token for the beta app, `FLY_API_TOKEN_BETA_ROLLBACK`, minted by xian (not a copy of alpha's; HOST's record). After approval the job reads beta's served sha again and refuses if it changed since the checks. While a run waits for approval it holds the promotion's concurrency group, so no promotion starts until he approves or rejects it. **Whoever dispatches a real rollback cancels that run themselves if xian has not approved it within 2 hours** (`gh run cancel <id>`), and says so to Exec and HOST; GitHub would otherwise let it wait, and block promotions, for up to 30 days (Arch, 12-12). The quiet check runs before the wait, so his approval is also his word on any activity that began meanwhile (HOST, 12-12). **Before the first real rollback, read the environment's rule:** `gh api repos/mediajunkie/piper-morgan-product/environments/beta-rollback -q '.protection_rules'` must show a `required_reviewers` rule. GitHub creates a missing environment with no rule the first time a job names it; with no token there the job refuses, but a token without the rule would deploy with no approval.

What refuses, and why (Arch, 12-11):
- **(a) Not served before:** there's no `piper-morgan:promote-<sha12>` image in beta's repository, the image's baked `PIPER_GIT_SHA` differs, or no finished release in beta's Fly release history ran that digest. The tag alone isn't proof, because the promote job writes it before it deploys. If alpha's token can't read the release history, it refuses too. An image beta never ran is a promotion, not a rollback.
- **(b) Across a migration:** `scripts/rollback_guard.py` refuses any `alembic/` difference between the target and the sha beta serves. In this first build that includes an additive one, which is a hand step (Arch reads the migration, xian decides). The job never runs a downgrade. Fly's release step still runs `alembic upgrade head`, and it's a no-op because the schema is the same.
- **(c) Behind a forward-only point:** `ops/forward-only.txt` lists changes older code can't read (2621, the standup encryption), and security fixes older code would reopen (2584, 2587, 2601's work-items closure). The change that creates such a point adds its line, naming its first served sha. A rollback behind one is refused, and recovery is a roll forward.
- Also: a hold file on main, beta not answering `/health`, the target being the sha already served, or not quiet without `quiet_override`.

After a real rollback, the job checks that beta attests the target sha. Write the served note as for a promotion: who dispatched it, the target and the sha it replaced, the refusals it passed, and the served sha read after. HOST writes a custody row from their own `/health` read.

**What a rollback does not undo:** it changes the image only. Fly secrets, the database and anything a backfill wrote stay as they are (backfills are what the forward-only list is for). Removing or editing a line in `ops/forward-only.txt` goes to HOST and Arch by mail first.

**A snapshot is a restore point, not a rollback.** A migration release needs xian's database snapshot taken just before it: `promote_precheck.sh` with `MIGRATION_APPROVED=yes` refuses without `SNAPSHOT_ID` and `SNAPSHOT_CREATED_AT`, and the served note pastes his `fly volumes snapshots list` line for that id (ids, sizes and times only). Restoring a snapshot loses everything written since, and until 2158's deletion record exists it brings back an erased account. So a restore is Arch's and HOST's joint read and xian's word, never part of any job.

## 18. The self-host release channel: `scripts/self_host_update.sh` (issue 2532, Arch's ruling, 2026-12-12)

Self-hosters follow annotated release tags `v0.9.N.0`, never a branch. A tag is cut only on a sha beta has served and Arch has validated, through the `cut-release` skill with PZ. `scripts/self_host_update.sh` is what the guide's "Update later" section tells a self-hoster to run. In order it: refuses if tracked files have local changes; fetches tags and finds the newest `v0.9.*`; refuses to move backwards, or from a commit the release does not contain; stops for a database backup (it prints the `pg_dump` line) when `alembic/` changed between the two, and goes on only on a typed `yes` or `--i-have-a-backup`; checks out the tag, runs `pip install -r requirements.txt` and `alembic upgrade head`; prints the from and to releases and the release-notes link. `--check` says what would happen and changes nothing. It never opens `.env`. A copy that is ahead of the newest release (anyone who followed the old guide's `git pull`) is left as it is and told to run the script again after the next release, which will contain their commit. The script's body sits in `main()` because the checkout replaces the script's own file while bash is running it.

Its harness is `scripts/test-self-host-update.sh` (real git, a throwaway origin with three release tags, a stub interpreter; 25 cases), and `tests/unit/scripts/test_self_host_update_2532.py` runs that harness in CI. **Not yet run against a real install:** Docs's run from the previous tag to a new one, migrations included, is the gate for publishing the guide's section (the ruling's row 5).

## Promotion checklist: read staging's sha from staging, not from the deploy-run list (Lead, 2026-10-16)

**Why:** the 10:51 dispatch under the standing grant was refused by the promote gate. The gate reads the sha staging's
machines are RUNNING (`fly-deploy.yml`, "Read the image AND the sha currently running on staging"); Lead's pre-dispatch
checklist had read "staging's sha" from the newest fly-deploy push run's head. Those were different: while Tests was red on
main, the known-broken guard skipped the deploy step of each push (the run still concludes success), so staging kept
serving the last sha deployed before the red (0e30760c79), whose Tests had failed.

**Recipe:** before any dispatch, `curl -s https://piper-morgan-staging.fly.dev/health` and use its `git_sha` as the sha to
probe (`SHA=<that full sha> GITHUB_REPOSITORY=mediajunkie/piper-morgan-product bash <gate probe>`); never the run list.
After a red→green on main, remember that staging does not redeploy until a push touching deployable paths lands.

**The pre-check, as a script (Lead, 2026-12-01, skill review issue 2486):** `scripts/promote_precheck.sh` runs this
checklist read-only and prints one line per check, then `READY` or `NOT READY` (exit 0, 1, or 3 when a check could not be
measured). It reads staging's sha from staging, applies the promote gate's own Tests rule (the same `TESTED_PATHS_RE`,
pinned by `tests/unit/test_templates_and_cli_trigger_tests_workflows.py`), and reads main's CI, the two hold files, running
deploys, beta's health, quiet verdict and uptime, the migrations between beta and staging, the health watch, and the
07:00-21:00 Pacific window. A migration reads `NO` until the caller holds xian's word and reruns with
`MIGRATION_APPROVED=yes`. It does not read the inbox and does not dispatch: after `READY`, re-read the inbox, then dispatch
in a separate command (`gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main -f promote_to_alpha=true`).

**Its running-deploys row (issue 2827, 2026-12-25).** Every push to main starts a staging deploy, a session-log push
included. The row passes over an active deploy, and names it, only when every file that differs between the commit staging
serves and the deploy's head is both outside Tests' trigger paths (the script's own `TESTED_PATHS_RE`) and left out of the
image by that head's `.dockerignore` (plain entries only; a wildcard entry leaves nothing out). The judgement is
`scripts/promote_deploy_blockers.py`. Any other deploy blocks, and so does one the row cannot read. A push that touches
`docs/` still blocks, because the image contains `docs/`.
It does not check for an announced test session on beta or a NOTICE memo naming the build; those stay the dispatcher's read.

**Which paths deploy (Lead, 2026-10-19):** `fly-deploy.yml` ignores `.claude/**`, `.github/**`, `**/*.log`, `deploy/fly/**`,
`dev/**`, `mailboxes/**`, `node_modules/**`, `tests/**`, `venv/**`. So a session log, a mailbox memo, a carry-forward, a
`decisions.log` line or a test-only commit never moves staging. On 2026-10-19 Tests went green at 10:44 and ten pushes
from six seats over the next twenty minutes were all of those kinds, so staging kept serving the red build's code and the
promotion gate (rightly) refused. To move staging after a red→green, land something under `docs/` (not `*.log`),
`services/`, `web/`, `scripts/` or `alembic/`, or wait for the next such push; then re-read staging's `/health` sha.

## Google Calendar for a hosted deployment (PM ruling 2026-10-01)

The Google OAuth **app** (client ID/secret) is deployment plumbing, set once by the operator as
Fly secrets — users never configure it; they only connect their own calendar. Env wins over the
admin-UI store (`oauth_handler.py`: env > IntegrationConfigService), and the settings page hides
the app-credential card from non-admins.

```
fly secrets set -a piper-morgan \
  GOOGLE_CLIENT_ID="<id>.apps.googleusercontent.com" \
  GOOGLE_CLIENT_SECRET="<secret>" \
  GOOGLE_SETTINGS_REDIRECT_URI="https://alpha.pipermorgan.ai/api/v1/settings/integrations/calendar/callback"
```
(`GOOGLE_SETTINGS_REDIRECT_URI` is the one the Settings → Calendar "Connect" flow uses —
`settings_integrations.py:1148`. **Set it explicitly.** If it's unset, the code falls back to `PIPER_BASE_URL`, which on alpha gives `https://piper-morgan.fly.dev/…`. On 10-15, Google refused that address with `redirect_uri_mismatch` (Web's step-C run). Better: set `PIPER_BASE_URL=https://alpha.pipermorgan.ai`. Every OAuth fallback builds on it (calendar, both Slack redirects, the Slack link URL), and nothing depends on the fly.dev form (Lead, 10-15). **But an explicit per-provider redirect secret overrides it.** On 10-15, alpha held explicit `GOOGLE_SETTINGS_REDIRECT_URI`, `SLACK_REDIRECT_URI`, `SLACK_SETTINGS_REDIRECT_URI` and `GITHUB_OAUTH_REDIRECT_URI` secrets, so setting `PIPER_BASE_URL` alone left calendar on fly.dev. Check `fly secrets list` and set the provider's own variable. An earlier note here said alpha already carried the value, and that was wrong. `GOOGLE_CALENDAR_REDIRECT_URI` is the
older setup-wizard flow's; since #2043 (10-16) its default derives from `PIPER_BASE_URL` with the router's real path,
`{base}/api/v1/setup/calendar/oauth/callback` (the old default was localhost and lacked `/api/v1`), so it needs no secret;
register that URL in Google Cloud only if the wizard is in use.) The
callback URL must be listed under Authorized redirect URIs on the OAuth client in Google Cloud
Console.

**Which redirect secrets a hosted deployment still needs (Lead, 2026-10-16, after #2043):** none, provided `PIPER_BASE_URL` is the
public host and each provider's console lists the base-derived callback (GitHub settings `…/api/v1/settings/integrations/github/callback`;
Slack settings `…/api/v1/settings/integrations/slack/callback` and wizard `…/api/v1/setup/slack/oauth/callback`; calendar settings
`…/api/v1/settings/integrations/calendar/callback` and wizard as above). Every default now derives from the base. An explicit per-provider
secret (`GITHUB_OAUTH_REDIRECT_URI`, `SLACK_REDIRECT_URI`, `SLACK_SETTINGS_REDIRECT_URI`, `SLACK_SETUP_REDIRECT_URI`,
`GOOGLE_SETTINGS_REDIRECT_URI`, `GOOGLE_CALENDAR_REDIRECT_URI`) overrides the base and is the one way a flow can still point at another
host; the proposal to unset them on alpha, provider by provider, is on #1852 (xian's hand). After the restart,
Settings → Calendar shows "Connect" for every user. The admin UI path remains as a fallback for self-hosters without
env access.
