#!/usr/bin/env bash
# Promotion pre-check for the dispatcher (Lead), read-only.
#
# Concept: docs/internal/operations/canonical-ops-recipes.md
#
# Reads what the promote job in .github/workflows/fly-deploy.yml reads, by the job's own
# rules, plus the standing grant's conditions the job does not hold
# (docs/internal/operations/alpha-promotion-standing-grant.md). It dispatches nothing and
# changes nothing. Exit 0 = every check reads ready; 1 = at least one does not; 3 = a
# check could not be measured (treated as not ready).
#
# It does NOT read the dispatcher's inbox. Re-read it after this passes, then dispatch in
# a separate command:
#   gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main -f promote_to_alpha=true
#
# History: written as a scratch file on 2026-11-23 after a dispatch was refused because
# the pre-check asked about Lead's commit, not the commit staging serves. Committed
# 2026-12-01 (skill review, issue 2486).
set -u

REPO="${GITHUB_REPOSITORY:-mediajunkie/piper-morgan-product}"
STAGING_HEALTH="${STAGING_HEALTH:-https://piper-morgan-staging.fly.dev/health}"
BETA_HEALTH="${BETA_HEALTH:-https://beta.pipermorgan.ai/health}"
# Mirrors TESTED_PATHS_RE in fly-deploy.yml ("Tests must have concluded success on the
# code staging serves"). Compared by tests/unit/test_templates_and_cli_trigger_tests_workflows.py.
TESTED_PATHS_RE='^(services/|tests/|web/|templates/|cli/|[^/]*\.py$|pyproject\.toml$|requirements[^/]*\.txt$|alembic/|scripts/|\.github/workflows/)'

not_ready=0
unmeasured=0
ok()   { echo "  ok    $*"; }
no()   { echo "  NO    $*"; not_ready=1; }
unk()  { echo "  ??    $*"; unmeasured=1; }

cd "$(git rev-parse --show-toplevel)" || exit 3
echo "promote pre-check at $(TZ=America/Los_Angeles date '+%Y-%m-%d %H:%M %Z')"

# 0. Hours (grant condition 4): 07:00 to 21:00 Pacific.
hour="$(TZ=America/Los_Angeles date +%H)"
if [ "$hour" -ge 7 ] && [ "$hour" -lt 21 ]; then ok "inside 07:00-21:00 Pacific"; else no "outside 07:00-21:00 Pacific"; fi

# 1. The commit staging serves, from staging itself (never the deploy-run list).
sha="$(curl -fsS --max-time 10 "$STAGING_HEALTH" 2>/dev/null \
  | python3 -c 'import sys,json; print(json.load(sys.stdin).get("git_sha",""))' 2>/dev/null)"
if [ -z "$sha" ]; then
  unk "staging /health gave no git_sha"
else
  ok "staging serves ${sha:0:10}"
  git fetch --no-tags --quiet origin main || unk "git fetch origin main failed"
  if ! git cat-file -e "${sha}^{commit}" 2>/dev/null; then
    unk "commit ${sha:0:10} is not in this clone after a fetch"
    sha=""
  fi
fi

# 2. Tests, by the gate's rule: success on that commit, or on its nearest tested ancestor
#    (searched from every parent) when nothing on Tests' trigger paths changed since.
runs_conclusion() {
  gh api "repos/${REPO}/actions/workflows/test.yml/runs?head_sha=$1&per_page=20" \
    -q '[.workflow_runs[] | select(.status=="completed") | .conclusion] | if index("success") then "success" else (.[0] // "none") end'
}
if [ -n "$sha" ]; then
  conclusion="$(runs_conclusion "$sha" 2>/dev/null)"
  n_runs="$(gh api "repos/${REPO}/actions/workflows/test.yml/runs?head_sha=${sha}&per_page=5" -q '.workflow_runs | length' 2>/dev/null)"
  if [ -z "$n_runs" ]; then
    unk "could not list Tests runs for ${sha:0:10}"
  elif [ "$conclusion" = "success" ]; then
    ok "Tests concluded success on ${sha:0:10}"
  elif [ "$n_runs" -gt 0 ]; then
    no "Tests on ${sha:0:10} reads '${conclusion}' (a run exists; the gate needs a completed success)"
  else
    run_heads="$(gh api "repos/${REPO}/actions/workflows/test.yml/runs?branch=main&per_page=100" -q '.workflow_runs[].head_sha' 2>/dev/null)"
    anc=""
    for c in $(git rev-list --max-count=2000 "${sha}^@"); do
      if grep -qx "$c" <<<"$run_heads"; then anc="$c"; break; fi
    done
    if [ -z "$run_heads" ]; then
      unk "could not list Tests' newest runs on main"
    elif [ -z "$anc" ]; then
      no "no ancestor of ${sha:0:10} within 2000 commits heads one of Tests' 100 newest runs"
    else
      changed="$(git diff --name-only "$anc" "$sha" | grep -E "$TESTED_PATHS_RE" || true)"
      anc_conc="$(runs_conclusion "$anc" 2>/dev/null)"
      if [ -n "$changed" ]; then
        no "tested paths changed since the nearest tested ancestor ${anc:0:10}: $(echo "$changed" | head -5 | tr '\n' ' ')"
      elif [ "$anc_conc" != "success" ]; then
        no "Tests on the nearest tested ancestor ${anc:0:10} reads '${anc_conc:-none}'"
      else
        ok "Tests concluded success on ${anc:0:10}; ${sha:0:10} differs only outside Tests' trigger paths"
      fi
    fi
  fi
fi

# 3. Every gating workflow on main (grant condition 1).
ci_out="$(scripts/main-ci-status.sh 2>/dev/null)"; ci_rc=$?
ci_line="$(printf '%s\n' "$ci_out" | tail -1)"
case "$ci_rc" in
  0) ok "$ci_line" ;;
  1) no "$ci_line" ;;
  *) unk "main-ci-status could not measure (rc $ci_rc)" ;;
esac
# 2775: a failed promotion dispatch no longer counts red above; say it here so the next dispatcher sees it.
disp_line="$(printf '%s\n' "$ci_out" | grep -F 'last promotion dispatch FAILED' | head -1)"
[ -n "$disp_line" ] && ok "note, not a block: ${disp_line#*; }"

# 4. No hold file on origin/main (the gate's own step).
for f in ops/alpha-hold.md ops/promote-hold.md; do
  if git cat-file -e "origin/main:$f" 2>/dev/null; then no "hold file on origin/main: $f"; else ok "no $f on origin/main"; fi
done

# 5. No fly-deploy run queued or in progress that could change staging (grant condition 1).
#    Issue 2827: every push to main starts a staging deploy, a session-log push included.
#    A deploy whose head differs from the commit staging serves only in files that are
#    outside Tests' trigger paths AND never in the image is passed over, and named. Any
#    other deploy still blocks, and so does one this row cannot read. The judgement is
#    scripts/promote_deploy_blockers.py, given this script's own TESTED_PATHS_RE.
active="$(gh run list -R "$REPO" --workflow fly-deploy.yml --limit 10 --json status -q '[.[] | select(.status!="completed")] | length' 2>/dev/null)"
if [ -z "$active" ]; then unk "could not list fly-deploy runs"
elif [ "$active" = "0" ]; then ok "no fly-deploy run queued or in progress"
else
  heads="$(gh run list -R "$REPO" --workflow fly-deploy.yml --limit 10 --json status,databaseId,headSha -q '.[] | select(.status!="completed") | "\(.databaseId) \(.headSha)"' 2>/dev/null)"
  blocking=0; passed=""
  if [ -z "$sha" ] || [ -z "$heads" ]; then
    blocking="$active"
  else
    while read -r run_id head; do
      [ -n "$run_id" ] || continue
      git cat-file -e "${head}^{commit}" 2>/dev/null || git fetch --no-tags --quiet origin main
      could="$(TESTED_PATHS_RE="$TESTED_PATHS_RE" python3 "$(dirname "$0")/promote_deploy_blockers.py" "$sha" "$head" 2>/dev/null)"; could_rc=$?
      if [ "$could_rc" -ne 0 ] || [ -n "$could" ]; then
        blocking=$((blocking + 1))
      else
        passed="${passed}${passed:+, }${run_id} (${head:0:10})"
      fi
    done <<<"$heads"
  fi
  if [ "$blocking" -gt 0 ]; then
    no "$blocking fly-deploy run(s) queued or in progress that could change staging${passed:+; passed over: $passed}"
  else
    ok "$active fly-deploy run(s) in progress, none can change staging: ${passed} differ from ${sha:0:10} only in files outside Tests' trigger paths and outside the image"
  fi
fi

# 6. Beta: healthy, database healthy, quiet, up 30 minutes (grant conditions 2 and 3).
beta="$(curl -fsS --max-time 10 "$BETA_HEALTH" 2>/dev/null)"
beta_sha=""
if [ -z "$beta" ]; then
  unk "beta /health did not answer"
else
  read -r b_status b_db b_quiet b_failed b_up beta_sha <<<"$(printf '%s' "$beta" | python3 -c '
import sys, json
d = json.load(sys.stdin); s = d.get("services") or {}; q = s.get("chat_turns_last_30m")
quiet = q.get("quiet") if isinstance(q, dict) else None
failed = q.get("record_failed_in_window") if isinstance(q, dict) else None
print(d.get("status") or "missing", s.get("database") or "unknown", quiet, failed, s.get("uptime_seconds"), d.get("git_sha") or "none")')"
  if [ "$b_status" = "healthy" ]; then ok "beta healthy on ${beta_sha:0:10} (database: $b_db)"; else no "beta status '$b_status' (database: $b_db)"; fi
  if [ "$b_quiet" = "True" ] && [ "$b_failed" != "True" ]; then ok "beta quiet for 30 minutes"
  elif [ "$b_quiet" = "None" ]; then unk "beta serves no quiet verdict; read the grant's clock window by hand"
  else no "beta not quiet (quiet=$b_quiet, record_failed_in_window=$b_failed)"; fi
  if [ "$b_up" = "None" ]; then unk "beta serves no uptime_seconds"
  elif [ "${b_up%.*}" -ge 1800 ]; then ok "beta up ${b_up%.*} s (needs 1800)"
  else no "beta up ${b_up%.*} s (needs 1800)"; fi
fi

# 7. Migrations between what beta serves and what staging serves. Any file listed means
#    the promotion needs xian's explicit word (grant conditions 1 and 5).
if [ -n "$sha" ] && [ -n "$beta_sha" ] && [ "$beta_sha" != "none" ]; then
  if git cat-file -e "${beta_sha}^{commit}" 2>/dev/null; then
    mig="$(git diff --name-only "$beta_sha" "$sha" -- alembic/versions)"
    if [ -z "$mig" ]; then ok "no migration between beta and staging"
    elif [ "${MIGRATION_APPROVED:-}" = "yes" ]; then
      ok "migration(s), approved by the caller (MIGRATION_APPROVED=yes): $(echo "$mig" | tr '\n' ' ')"
      # Issue 2577, HOST's fork-2 ruling (A): a migration release needs a database snapshot
      # taken by xian just before it (fly volumes snapshots create <vol> -a piper-morgan-db),
      # named here with its created-at time. This cannot verify the id (no token for the db
      # app, by HOST's choice); the served note carries xian's own `snapshots list` line.
      if [ -z "${SNAPSHOT_ID:-}" ] || [ -z "${SNAPSHOT_CREATED_AT:-}" ]; then
        no "a migration release needs SNAPSHOT_ID and SNAPSHOT_CREATED_AT from xian's snapshot taken just before it (issue 2577)"
      else
        ok "snapshot named for this migration release: ${SNAPSHOT_ID} created ${SNAPSHOT_CREATED_AT} (paste xian's snapshots-list line into the served note)"
      fi
    else no "migration(s) need xian's word (rerun with MIGRATION_APPROVED=yes once you hold it): $(echo "$mig" | tr '\n' ' ')"; fi
    if [ "$beta_sha" = "$sha" ]; then no "beta already serves ${sha:0:10}; nothing to promote"; fi
  else
    unk "beta's commit ${beta_sha:0:10} is not in this clone"
  fi
fi

# 7b. Parity, by the gate's own rule (Arch, 2026-12-04). The promote job's first step runs
#     scripts/check-release-parity.sh on the commit staging serves and refuses when main's
#     runtime files have moved past it. This pre-check did not, so on 12-04 it said READY
#     four minutes after a code landing and the dispatch failed closed (run 47399648904).
#     It runs the same script, so the two cannot disagree. Exit 0 is parity (or every gap
#     named in release-exclusions.txt); exit 1 is a gap; anything else is unmeasured.
if [ -n "$sha" ] && git cat-file -e "${sha}^{commit}" 2>/dev/null; then
  parity_out="$("$(dirname "$0")/check-release-parity.sh" "$sha" 2>&1)"; parity_rc=$?
  case "$parity_rc" in
    0) ok "parity: main's runtime files match what staging serves" ;;
    1) no "parity gap: main's runtime has moved past staging (wait for staging's deploy): $(echo "$parity_out" | grep '^  ' | sort -u | head -8 | tr -s ' \n' ' ')" ;;
    *) unk "the parity check did not run (exit $parity_rc)" ;;
  esac
fi

# 8. Spacing (grant condition 4): the health watch has run green since the last promotion.
watch="$(gh run list -R "$REPO" --workflow alpha-health-watch.yml --limit 1 --json conclusion,status -q '.[0] | "\(.status) \(.conclusion)"' 2>/dev/null)"
case "$watch" in
  "completed success") ok "health watch: latest run green" ;;
  "") unk "could not read the health watch" ;;
  *) no "health watch: latest run reads '$watch'" ;;
esac

if [ "$unmeasured" = "1" ]; then echo "NOT READY: at least one check could not be measured"; exit 3; fi
if [ "$not_ready" = "1" ]; then echo "NOT READY"; exit 1; fi
echo "READY (now re-read the inbox, then dispatch in a separate command)"
