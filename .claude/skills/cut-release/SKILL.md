---
name: cut-release
description: Execute a Piper Morgan release end-to-end — pre-flight, version bump, doc updates (version strings AND prose body as separate explicit tasks), git ops, GitHub release, production branch, post-release audit. Invoke instead of reading the runbook directly.
scope: cross-role
version: 1.5
created: 2026-06-20
concept: "Concept: docs/internal/operations/deploy-environments-and-release-train.md (added 2026-10-14, sunset-or-renew inventory; CIO)"
---

# cut-release

Execute a Piper Morgan release. Companion skill to `docs/internal/operations/release-runbook.md` — the runbook is the reference; this skill is the executable procedure that makes doc-body updates non-skippable.

**Primary failure mode this skill prevents**: bumping the version header without updating the prose body (What's New, Testing Focus, What's Working). These are distinct tasks; the skill treats them as such.

## When to Use

When PM says "cut a release", "cut v0.8.X", or "do a release". Always invoke this skill — do not work from memory.

## Inputs You Need Before Starting

- **NEW_VERSION** — e.g. `0.8.8`
- **PREV_VERSION** — e.g. `0.8.6` (the version currently in the files)
- **CUT_COMMIT** — the git commit hash the release is cut from
- **MILESTONE** — what sprint/milestone this covers, e.g. "D1/RECONNECT"
- **PREV_TAG** — the previous git tag, for commit log range

If any of these are unclear, ask PM before starting. A release cut on the wrong commit or wrong version is hard to undo.

---

## Self-host subdot releases (v0.9.N.M) — ordering is reversed from Phases 1–6 below

Self-host releases (`v0.9.0.1`, `v0.9.0.2`, …; the self-host release channel, issue #2532, Arch's shape ruling 2026-12-12, corrected 2026-12-24) are tagged on **a sha beta has already served and Arch has already validated** — never on a fresh commit made for the cut. There's no deploy step for this release type (the code is already live on beta), so the normal "bump → tag → deploy" order (Phases 1→2→4→5) doesn't apply. Use this order instead:

1. **The version bump is an ordinary commit on `main`**, string-only (`VERSION` and `pyproject.toml` to the release number, Phase 2's checker below), landed after any promotion precheck already in progress finishes (so it doesn't move staging out from under that check).
2. **It rides the next promotion.** Arch validates that promotion as usual: healthy, the bump commit an ancestor, `/health` reporting the new version string. **Do not tag before this validation lands** — look for Arch's "Promotion N validated: beta `<sha>`" entry in `docs/internal/architecture/decisions/decisions.log`.
3. **The tag goes on that served, validated sha**: `git tag -a v{NEW_VERSION} {VALIDATED_SHA} -m "..."`, naming the promotion it was cut from. No separate "bump then tag at HEAD" step; the validated sha already carries the bump.
4. **Prepare only; never push.** The cutting role creates the tag locally — worktree refs are shared across the whole repo, so it's already visible to whoever has push authority, without being pushed. xian pushes every `v0.9.*` tag himself (HOST's no-bypass ruling); once pushed, a wrong tag can't be deleted or moved (the `v0.9.*` tag-protection ruleset blocks it) — get this right before handing over the push line. Phase 6 (GitHub Release, with release notes) still applies; Phase 5 (fly deploy) does not — there's nothing to deploy.
5. **For the release after this one:** land the version bump *before* the sprint-close promotion's precheck starts, so the sprint-close sha itself already carries it and the tag can go on that exact sha with no slip.

**Why this differs from the normal order:** a version-bump commit made ad hoc for the cut (never itself served on beta) and tagged directly would violate the self-host channel's own invariant — "what self-hosters run is a subset of what beta ran" — even though the diff is string-only. `/health` reads `VERSION` from the running image (`services/api/health/deploy_identity.py`), so a self-hoster on a tag whose bump was never served would see the wrong version in their own health check. The bump has to earn its place in the served tree the same way any other change does. (Arch, 2026-12-24, correcting an ambiguity in the 2026-12-12 ruling that this skill's own Phase 2 line — "bumps it to the tag's number in the cut commit" — had left open for the self-host case; decisions.log and `docs/internal/architecture/decisions/decisions.log`.)

---

## Phase 1 — Pre-flight (do not skip)

**⭐ #1413 CONTENT-PARITY GATE (added 2026-08-04)**: run `scripts/check-release-parity.sh`
FIRST. A "full-parity" claim is a statement about a *moment* (the 7/16 incident: the claim
aged 48 minutes and silently dropped a live login fix → two-day latent login regression).
The script refuses on any unexplained content gap between the release ref and origin/main;
intentional exclusions go in `release-exclusions.txt` AND the release notes verbatim —
empty diff or explained lines, never silent gaps.

```bash
# 1. Confirm cut commit
git log --oneline {PREV_TAG}..HEAD | head -20
# Identify the commit that closes the milestone gate

# 2. Confirm tests
python -m pytest tests/ --collect-only -q 2>/dev/null | tail -3
# Record: N tests collected

# 3. No open P0 blockers
gh issue list --label P0 --state open --repo mediajunkie/piper-morgan-product
# Expected: empty
```

Stop and surface to PM if: cut commit is ambiguous, tests are broken, P0 is open.

---

## Phase 2 — Version bump + release notes

### pyproject.toml AND the repo-root VERSION file (both, always)
```bash
# Change: version = "{PREV_VERSION}" → version = "{NEW_VERSION}" in pyproject.toml
# Change: the repo-root VERSION file → {NEW_VERSION}   ← #1839's /health reads THIS file
# Verify BOTH with the existing checker (added to this skill 2026-09-21 after the
# v0.8.13.0 cut shipped with VERSION stale — the deployed /health would have reported
# the previous version):
python scripts/check-version-consistency.py   # must print OK
```

### Create release notes
File: `docs/releases/RELEASE-NOTES-v{NEW_VERSION}.md`

Write it fresh — do not copy-paste the previous release notes. Required sections:
- Summary (2-3 sentences: what milestone, quality posture, test count)
- What's New (organized by theme, each item links to its issue)
- Known limitations (honest — what's still rough for alpha testers)
- Version mechanics (cut commit, tag, pyproject note if applicable)
- Upgrade instructions

---

## Phase 3 — Documentation updates (THE HIGH-FAILURE ZONE)

Work through this list in order. For each file: **read it first**, then make the specified changes. Do not treat "update version" as sufficient for any file that has body content.

### 3a. docs/releases/README.md
- [ ] "Current Version" line → NEW_VERSION
- [ ] Add row to Release History table (version, date, type, highlights)
- [ ] Update "Last updated" date

### 3b. docs/BETA_QUICKSTART.md
**Two separate tasks — do not conflate:**

**Task 1 — version strings** (grep-able):
- [ ] Header `**Version**: X.Y.Z` → NEW_VERSION
- [ ] Footer "This is alpha software (X.Y.Z)" → NEW_VERSION
- [ ] "Last Updated" date → today

**Task 2 — prose body** (requires rewriting, not just find/replace):
- [ ] **"What's New" section**: rewrite entirely. Describe the features that shipped in THIS release, in plain language a developer-tester will understand. Do not leave the previous version's feature descriptions. Each bullet should describe a real user-facing change.
- [ ] **"Testing Focus" section**: rewrite entirely. What should testers pay attention to in THIS release? What's newly shipped and needs eyes?
- [ ] **"What's Working" section**: update to reflect current capabilities. Remove features that have been superseded; add what's genuinely stable in THIS release.

**Verification**: after editing, `grep -n "0\.8\." docs/BETA_QUICKSTART.md` — all version references should be NEW_VERSION. Read the What's New section and ask: does this describe what THIS release ships, or the previous one?

### 3c. docs/BETA_TESTING_GUIDE.md
- [ ] Header version + Last Updated
- [ ] **"What's New" section**: rewrite for THIS release (same discipline as Quickstart)
- [ ] **"Testing Focus"**: update for what's new to test
- [ ] Footer version

### 3d. docs/BETA_KNOWN_ISSUES.md
- [ ] Header version, title line `(vX.Y.Z)`, Last Updated
- [ ] Check GitHub for open bugs: `gh issue list --label bug --state open`
- [ ] Move any fixed issues OUT of Known Issues (the tester page may say "Fixed in": it describes a release)
- [ ] Add any newly discovered issues. A limit that meets PPM's three-part rule (a limit of something offered, can cost a person time, data or a wrong belief, safe to say before the fix is live) goes in `docs/known-limits.md` instead, with no issue number (the number goes in the `d-known-limits` notes of `docs/internal/design/tier1-corpus-manifest.csv`). The tester page links to it and keeps only tester-only items.
- [ ] `docs/known-limits.md`: a fixed limit is DELETED from it, never marked fixed, in a commit that has the fix as an ancestor (Arch, 11-13). PPM passes membership on every added or removed row, CXO passes the words, Docs re-verifies each row on the served build and sets `last_verified` only for rows actually read. See #2355 part (d).
- [ ] Update "Needs Testing" for this release
- [ ] Keep under 200 lines (if longer, content is misplaced)

### 3e. ~~docs/ALPHA_AGREEMENT_v2.md~~ — retired from releases (2026-10-16)
Don't bump it. It's scoped to the self-install alpha (banner at the top) and doesn't describe hosted Piper;
version bumps made it look current. xian's OK via Exec, 10-16. Hosted Terms are being written separately
(Terms option 2, CXO owns the plan).

### 3f. docs/briefing/BRIEFING-CURRENT-STATE.md (short "Now" page since 2026-10-08)
- [ ] Overwrite the **Version** line (tag, date, your attestation) and the **Alpha (live)** line once deployed
- [ ] Bump front-matter `last_updated`; run `python3 scripts/check-current-state.py`
- (No Version History table or Recent Progress any more: release history lives in the release notes and the omnibus.)

### 3g. docs/operations/alpha-onboarding/email-template.md
- [ ] Version in header
- [ ] Version in body text (may appear multiple times)
- [ ] Footer version / "Last Updated"

### 3h. docs/versioning.md (if it exists)
```bash
ls docs/versioning.md docs/VERSION_NUMBERING.md 2>/dev/null
```
- [ ] "Current Version" at top → NEW_VERSION
- [ ] Add row to Version History table
- [ ] Footer date

### 3i. docs/README.md
- [ ] Release notes quick link (line ~18) → new version

---

## Phase 4 — Git ops

```bash
# Fix newlines
./scripts/fix-newlines.sh

# Stage with explicit paths (never git add -A)
git add pyproject.toml \
  docs/releases/RELEASE-NOTES-v{NEW_VERSION}.md \
  docs/releases/README.md \
  docs/BETA_QUICKSTART.md \
  docs/BETA_TESTING_GUIDE.md \
  docs/BETA_KNOWN_ISSUES.md \
  docs/known-limits.md \
  docs/briefing/BRIEFING-CURRENT-STATE.md \
  docs/operations/alpha-onboarding/email-template.md \
  docs/versioning.md \
  docs/README.md

git diff --cached --name-only   # Verify: only expected files

git commit -m "release: v{NEW_VERSION} — {MILESTONE}"

# Tag at cut commit (not HEAD if different)
git tag -a v{NEW_VERSION} {CUT_COMMIT} -m "Release v{NEW_VERSION} — {MILESTONE}"
# If cutting at HEAD:
git tag -a v{NEW_VERSION} HEAD -m "Release v{NEW_VERSION} — {MILESTONE}"

git push origin HEAD:main
git push origin v{NEW_VERSION}
```

---

## Phase 5 — Deploy source (`origin/main`; the `production` branch was retired 2026-09-29)

**Deploys come from `origin/main`.** The `production` branch retired with the droplet at cutover
step 11 (2026-09-29, PM-ruled); there is no second lineage to advance. PM's original intent for that
branch — *a stable cut for testers while `main` moves* — is being rebuilt as a mechanism by the
deployment-pipeline plan §4e (CI deploys `main` to `piper-morgan-staging`; promotion to alpha is a
deliberate act), Pard building. Until §4e lands, the release IS the deploy: tag the commit, then
deploy that exact commit.

**⭐ #1413 DEPLOY-SOURCE RULE, restated for the Fly era**: an environment must never be NEWER
than its release lineage. The lineage is `origin/main`, so: deploy the tag's commit or a LATER
`origin/main` tip from a detached throwaway worktree, never a feature branch or a dirty checkout —
`fly deploy -a piper-morgan --remote-only --build-arg PIPER_GIT_SHA=$(git rev-parse HEAD)` — and
run the parity gate against what you deploy: `scripts/check-release-parity.sh <ref>` must say
PARITY OK. Verify `/health`'s `git_sha` equals the deployed commit afterwards; a deploy is not done
on an exit code.

---

## Phase 6 — GitHub Release

```bash
gh release create v{NEW_VERSION} \
  --title "v{NEW_VERSION} — {MILESTONE}" \
  --notes-file docs/releases/RELEASE-NOTES-v{NEW_VERSION}.md \
  --latest
```

---

## Phase 7 — Post-release audit (do not skip)

### Version string audit
```bash
# Scan for any docs still referencing PREV_VERSION (excluding historical release notes)
grep -r "{PREV_VERSION}" docs/ --include="*.md" | grep -v "docs/releases/"
```
Any hits are stale. Update them.

### Content accuracy audit
Read each of these sections and confirm they describe THIS release, not the previous one:

| Doc | Section to read | What to verify |
|-----|-----------------|----------------|
| BETA_QUICKSTART | What's New | Features are from THIS release |
| BETA_QUICKSTART | What's Working | Capabilities list is current |
| BETA_QUICKSTART | Testing Focus | Reflects what's newly shipped |
| BETA_TESTING_GUIDE | What's New | Same check |
| BETA_KNOWN_ISSUES | Known Issues | Fixed issues removed; new issues added |
| known-limits | every row | Fixed limits deleted, new ones meet PPM's rule, no issue numbers |

If any section still describes old functionality: fix it now, before the release is done.

### Deployment
```bash
# Deploys run from ANY seat PM directs (measured 2026-09-24: Lead's seat deployed v121–v126),
# from a DETACHED, CLEAN worktree at origin/main — never PM's checkout, never a feature branch.
rm -rf /tmp/deploy-wt && git worktree add --detach /tmp/deploy-wt origin/main && cd /tmp/deploy-wt
fly deploy -a piper-morgan --remote-only --build-arg PIPER_GIT_SHA="$(git rev-parse HEAD)"
#   PIPER_GIT_SHA is what /health's git_sha reads; without it /health says "unknown" (#1839/#1849).
#   The release_command runs `alembic upgrade head` before the new machine takes traffic.
cd - && git worktree remove --force /tmp/deploy-wt
# READ, never an exit code: the NEW version + the sha you just built.
curl -s https://alpha.pipermorgan.ai/health | head -c 320
fly releases -a piper-morgan | head -3        # newest vN "complete"
# This is the check that caught the unmounted-router gap on 09-21 and the dangling import on 09-23.
# Until the §4e CI deploy path lands (Pard), this is the whole deploy. PM's local checkout is
# never the source: `scripts/sync-pm-local.sh` fast-forwards it AFTER, for PM's reading.
```

---

## Completion matrix

Paste this into your session log when done:

```
## Release v{NEW_VERSION} Completion Matrix

Phase 1 — Pre-flight
- [ ] Cut commit identified: {CUT_COMMIT}
- [ ] Tests passing: N collected
- [ ] No open P0s

Phase 2 — Version bump
- [ ] pyproject.toml bumped
- [ ] Release notes written (not copy-pasted)

Phase 3 — Documentation
- [ ] docs/releases/README.md
- [ ] docs/BETA_QUICKSTART.md — version strings AND prose body
- [ ] docs/BETA_TESTING_GUIDE.md — version strings AND prose body
- [ ] docs/BETA_KNOWN_ISSUES.md
- [ ] docs/known-limits.md
- [ ] docs/briefing/BRIEFING-CURRENT-STATE.md
- [ ] docs/operations/alpha-onboarding/email-template.md
- [ ] docs/versioning.md
- [ ] docs/README.md

Phase 4 — Git ops
- [ ] Committed with explicit paths
- [ ] Tag created at cut commit
- [ ] Pushed to main + tag

Phase 5 — Deploy source
- [ ] deployed from the tag's commit; parity gate PARITY OK against the deployed ref; /health git_sha verified

Phase 6 — GitHub Release
- [ ] gh release create v{NEW_VERSION} published

Phase 7 — Audit
- [ ] Version string grep: no stale hits
- [ ] Content accuracy: What's New sections describe THIS release
- [ ] Deployed from a detached clean worktree at origin/main (or surfaced to PM if the seat can't); /health attests version + sha
```

---

## Anti-patterns

| Don't | Why |
|-------|-----|
| Bump version string only, skip prose | "Update version" means TWO tasks: number + body. The body is the one that rots. |
| Copy-paste release notes from last release | Testers read these. Stale notes erode trust. |
| `git add -A` or `git add docs/` | Sweeps stale untracked files into the commit. Explicit paths only. |
| Skip the content accuracy audit | The grep catches version strings; the audit catches stale prose. Both required. |
| Call the release done without a GitHub Release | The tag is internal; the GitHub Release is what testers see. |

---

## Changelog

- **v1.5** (2026-12-24, PZ): added the "Self-host subdot releases" section, resolving an ambiguity between this skill's own Phase 2 line ("bumps it to the tag's number in the cut commit") and #2532's "tag only a served, validated sha" invariant — Arch's 2026-12-12 ruling didn't say which wins for a self-host cut, and the first actual v0.9.0.1 cut (2026-12-24) hit it directly. Arch's correction (mail `01MAN7Y9GQG2939BY3FJH9K2FT`, replying to PZ's `01MAN7MSNJZNS6T3H2JB6E7CBV`): the bump is an ordinary commit that rides the next promotion and is validated before any tag, never a commit made solely for the cut. Arch committed to reading this edit once posted ("That's yours or Docs's edit, and I read it").
- **v1.4** (2026-11-13, Docs): Step 3d now routes limits that meet PPM's rule to `docs/known-limits.md` (the Tier 1 corpus file, no issue numbers, fixed limits deleted not marked fixed) and lists it in the staging and completion checks. Arch's ruling 01M7APG3SB, PPM 01M7AP6MM5, CXO's go 01M7AQHDM7. The tester page keeps its issue numbers and "Fixed in".
- **v1.3** (2026-09-29, Lead): `production` branch DELETED at cutover step 11 (PM-ruled); Phase 5 is now the single-lineage rule, pointing at pipeline plan §4e for the stable-cut-for-testers mechanism.
- **v1.2** (2026-09-24, Lead): Phase 5 rewritten for the Fly era — `production` is retiring, deploys come from `origin/main`; Phase 7's deployment block is the actual `fly deploy` from a detached clean worktree with the sha build-arg and the `/health` READ, replacing the droplet instructions. Completion matrix updated to match.

- **v1.1** (2026-09-21, Lead): Phase 2 now bumps the repo-root VERSION file alongside
  pyproject and runs `scripts/check-version-consistency.py` (the v0.8.13.0 cut shipped
  with VERSION stale — the file #1839's /health reads; caught by the same-session docs
  audit). Phase 7's deployment note gains the PIPER_GIT_SHA build-arg + the live
  /health identity check.
- **v1.0** (2026-06-20, PA): Initial skill. Created after BETA_QUICKSTART was discovered with stale body content post-v0.8.8 release — version header bumped but "What's New", "Testing Focus", and "What's Working" sections still described v0.8.6 features. Root cause: runbook listed "Update Version and 'What's New' section" as one checkbox item; under time pressure it read as one action (bump the number). This skill splits them explicitly and makes prose rewrites non-skippable.
