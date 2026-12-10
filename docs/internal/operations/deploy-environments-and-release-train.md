# Deploy Environments & the Release Train

**STATUS: Phases 0–1 are CURRENT PRACTICE (operating today). Phases 2–4 are a PROPOSAL — written down per the write-it-down-even-unratified discipline; PM ratification pending.**

> ⚠️ **UPDATED 2026-09-22 (Lead) — THE DROPLET ERA ENDED TODAY.** alpha.pipermorgan.ai is now
> **served by Fly** (cutover complete, `docs/internal/operations/alpha-fly-cutover-runbook-2026-09-22.md`;
> authority decisions.log 2026-07-10 + 2026-09-21). The droplet was **destroyed 2026-09-29** and the `production` branch **deleted** the same morning (runbook step 11, PM-ruled).
> Deploys to alpha are currently **manual `fly deploy --remote-only --build-arg PIPER_GIT_SHA=$(git rev-parse HEAD)`
> from `origin/main` under a per-window grant**; the durable path is §4e of the deployment-pipeline
> plan (CI deploy, builder pending PM's naming). Tables and diagrams below marked (superseded) are
> retained for the record.
> ⚠️ **UPDATED 2026-10-15 (Lead) — the release train is now the workflow `.github/workflows/fly-deploy.yml`.**
> Every push to `main` deploys the **staging** Fly app (`piper-morgan-staging`, read its sha at
> `https://piper-morgan-staging.fly.dev/health`); the manual `fly deploy` below is history. **Alpha** moves only by a
> `workflow_dispatch` of the same workflow with `promote_to_alpha=true`, on PM's explicit word or, since 2026-10-16, under his standing grant (`alpha-promotion-standing-grant.md`), which copies the image
> staging serves to the alpha app after its gate checks that the Tests workflow concluded success on the sha staging serves
> (or, since 2026-10-13/14, on its nearest tested ancestor when only untested paths changed since). The copied image is
> named by digest, never by tag: `scripts/read_staging_image_digest.py` reads it from `flyctl status --json` and the
> promotion refuses when the started machines do not serve one digest (#2177, 2026-10-25). No approval step exists
> since 2026-10-13. Procedure and gate history: decisions.log 2026-10-13 and 2026-10-14 (17:31 CIO; 20:51 Lead). This is the
> concept the workflow's `Concept:` line points at: `main` is the staging branch, alpha is a promotion of a tested staging build.

**Owner**: Lead Dev · **Created**: 2026-07-12 (PM-requested during the beta cutover) · Decisions feeding this doc: decisions.log 2026-07-10 (#1278 walkthrough), the 7/10 staging-branch conversation (PM + Lead).

---

## The one-screen answer to "where does code go?"

```
worktrees (claude/*)  →  main  →  ┌─ alpha.pipermorgan.ai  (Fly app piper-morgan — since 2026-09-22)
   development           staging  └─ beta.pipermorgan.ai   (same Fly app; PM-only, OAuth mismatched since the cut)
                                      (production branch: DELETED 2026-09-29 — one lineage, origin/main)
```

1. **Development happens in ephemeral worktree branches** (`claude/*`, Model B). Every agent works there; finished units push to `origin/main` continuously.
2. **`main` IS the staging branch.** It's where the cohort's work integrates, where CI gates run (Security suite, Architecture Enforcement incl. the ADR-077 D4 lint), and where code soaks before a release. We do not have — and at current scale do not need — a separate `staging` branch: main's continuous-integration discipline plus the release-cut ritual below already provides the main→release quality boundary.
3. **`production` is the external-share branch.** Releases are *cut* onto it (temp-worktree cherry-pick of the release payload + VERSION/pyproject bump — see `cut-release` skill + the v0.8.10.x train), never developed on.

## Where each environment gets its bits (TODAY — Phase 1, parity)

| Environment | URL | Host | Deploys from | How |
|---|---|---|---|---|
| **Alpha** | alpha.pipermorgan.ai | **Fly.io app `piper-morgan` (since 2026-09-22)** | `origin/main` | `fly deploy --remote-only --build-arg PIPER_GIT_SHA=$(git rev-parse HEAD)` (manual, grant-gated; CI path = plan §4e); verify via `/health` version+sha |
| *(superseded 09-22)* Alpha-on-droplet | — | DigitalOcean droplet (PM's VPS), stopped-warm to ~09-29 | `production` | `git archive origin/production \| ssh … tar -x` then `./deploy.sh` |
| **Beta** | beta.pipermorgan.ai (+ piper-morgan.fly.dev) | Fly.io (`personal` org) | `production` — **same cut** | `flyctl deploy --remote-only` from the repo (fly.toml; release_command runs the migrate); sidecars `piper-morgan-chroma` / `piper-morgan-gh-mcp` deploy from `deploy/fly/*.fly.toml` |

**Why both get the SAME cut right now**: beta's current job is *proving it matches alpha* (internal testing, #1386 gate execution). Parity is the point. One release train, two targets; a release isn't "done" until both boxes verify.

**Environment-specific state that is NOT in git** (the checklist that made the cutover real):
- **Secrets** — `fly secrets` is the one hosted store since 09-22 (droplet `/opt/piper/.env` is historical; ENCRYPTION_MASTER_KEY was set from the droplet value at the cutover — same key, never regenerate). GitHub OAuth: the Fly app now runs the **"Piper Morgan Alpha"** OAuth app (client + callback moved at cutover step 9b); **beta.pipermorgan.ai's GitHub login is therefore mismatched** (PM-only host, accepted per PM's alpha-canonical ruling). Slack/Google redirect URIs still carry fly.dev values — #1852.
- **Databases diverge** — beta's Postgres was seeded from a 2026-07-10 alpha snapshot; from that moment the two histories fork. A fresh re-migration (pg_dump → machine-side restore, minutes) is a *decision*, taken at most once more: right before beta becomes the primary surface.
- **`connector_bindings.mcp_server_ref` currently stores literal per-environment URLs** (compose hostname on alpha, `.internal` on Fly). Until ADR-070 Amendment A's resolver lands (task queued), any DB copy between environments requires the repoint step.

## Phase 2 — when beta needs to run AHEAD of alpha (the canary split)

**Trigger**: the first time we want a build on beta that alpha shouldn't have (release candidates for internal testing while alpha stays stable for alpha invitees + the PM/PA MCP-rig work).

- Beta becomes the **canary**: deploys from `main` cuts (or a then-created `staging` branch if we want named RC tags — decide at trigger time; the mechanics are a one-flag difference).
- Alpha stays the **stable** surface on `production`.
- Declare the split in decisions.log + here; nothing needs pre-building.

## Phase 3 — public beta (PM's "does production now go to beta?" — answer: yes)

**Trigger**: beta invitations go out (gate #1386 passed, per PPM's recommendation executed against the Fly artifact).

- `production` cuts deploy to **beta.pipermorgan.ai as the primary public surface** (if Phase 2 happened, beta "graduates" back from canary to stable at this moment — and the canary role moves to a fly `staging` app if still wanted).
- **Alpha enters sunset**: parallel-run continues only for the alpha cohort's migration window (their re-invite to beta), then the droplet is decommissioned per #1278's checklist (final backup, nothing load-bearing).
- One decision to make then: whether alpha-era user data merges into beta's DB (a second snapshot-migration) or alpha users start fresh. **PM call at the time; both are cheap at current data sizes.**

## Phase 4 — 1.0 / post-beta (envisioning; deliberately loose)

The natural end-state is a boring, conventional three-tier:

```
worktrees → main (CI) → staging env (auto-deploy from main) → production env (cut + promote)
                         staging.pipermorgan.ai                app.pipermorgan.ai (or www)
```

- **beta.pipermorgan.ai likely *becomes* the staging environment** (rename or CNAME) once a real production hostname exists — the Fly infrastructure is already the right shape for both.
- The release ritual stays: cuts onto `production`, promoted only after staging verification; the #1386-style gate becomes a *release* gate template rather than a one-off.
- Open questions parked for then: production hostname choice; whether prod gets its own Fly org (billing/isolation — apps can move orgs); multi-region; whether the droplet has any residual role (none expected).

## The refactor worth doing regardless of phase (small, already queued)

1. **ADR-070-A resolver** (task #108) — kills the per-environment binding-repoint step.
2. **A `deploy-release` skill** codifying the two-target deploy + verification (droplet loop + fly deploy + both container-verifies) so releases stay one-command-per-target. *(Candidate; not yet written.)*
3. When Phase 2 triggers: CI deploy automation (push-to-production → both deploys) is the moment auto-deploy earns its complexity — not before.

---
*Update this doc when any phase-trigger fires; each phase transition is a decisions.log entry. A stale phase label here is worse than no doc — the noticer-updates-stale-state rule applies.*

## The staging deploy retries once on one Fly-side failure (issue 2523, 2026-12-05)

The staging step runs `scripts/staging_deploy_with_one_retry.sh` instead of calling `flyctl deploy` itself. The script runs the same deploy and retries it once, only when the failed attempt's output holds both `Main child exited normally with code: 0` (the release command succeeded) and `exited with non-zero status of -1` (Fly then failed the deploy). Any other failure fails on the first attempt, and a second failure of any kind fails the step. The promotion to alpha and the MCP deploy are never retried. xian approved it on 2026-12-05 after three such failures in two weeks with nothing wrong in the code.

The script runs with the staging step's Fly token, so it is part of the deploy path: a change to it is reviewed as a change to `.github/workflows/fly-deploy.yml` is (not routine; HOST reads it; one that is not purely a tightening needs xian's yes). One case has not been seen and is a claim, not a test: a deploy with a real migration whose release command exits 0 and then draws the -1, so the retry runs the release command a second time.

## The MCP app deploys only behind beta's migrations (issue 2504, 2026-12-04)

The MCP app (`piper-morgan-mcp`) shares beta's database, and its deploy job (`deploy-mcp` in `.github/workflows/fly-deploy.yml`) runs no migration. A migration reaches that database only through a promotion to beta, and a promotion carrying a migration needs xian's word.

Arch's rule (decisions.log, 2026-12-03): the MCP app is deployed only from a commit with no change under `alembic/versions` since the commit beta serves.

`scripts/mcp_migration_guard.sh` makes that rule a step in the job, before the token gate. It takes the sha beta's `/health` reports and refuses when any file under `alembic/versions` differs between that commit and the one being deployed. It also refuses when the sha is unread, is not a full sha, is missing from the checkout, or is not an ancestor of the commit being deployed. An unknown never passes. When it refuses: promote main to beta first, then dispatch the MCP deploy again.

Found by PZ on 2026-12-03, before any deploy: issue 2457's migration added a column the MCP app's models read.
