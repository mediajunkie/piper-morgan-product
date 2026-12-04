#!/usr/bin/env bash
# Concept: docs/internal/operations/deploy-environments-and-release-train.md
# Issue 2504: the MCP deploy refuses when main has a migration beta has not run.
#
# The MCP app shares beta's database, and its deploy job runs no migration. Deployed from
# a main whose models name a column beta's database does not have yet, every read through
# those models fails (found by PZ on 2026-12-03 for 2457's migration, before any deploy).
# Arch's rule (decisions.log, 2026-12-03): the MCP app is deployed only from a commit with
# no change under alembic/versions since the commit beta serves.
#
# Usage: mcp_migration_guard.sh <beta's served sha> [<commit being deployed>, default HEAD]
# Exit 0 only when the served sha is a full sha, is an ancestor of the commit being
# deployed, and nothing under alembic/versions differs between the two. Every other
# case exits 1: an unknown never passes. It runs no flyctl and reads no secret.
set -u

beta_sha="${1:-}"
deploying="${2:-HEAD}"

refuse() {
  echo "::error title=$1::$2 Nothing was deployed."
  exit 1
}

case "${beta_sha}" in
  '' | *[!0-9a-f]*)
    refuse "Beta's served commit not read" \
      "Beta's /health did not give a full commit sha, so this job cannot tell whether main has a migration beta has not run. Read beta's /health, then dispatch again."
    ;;
esac
[ "${#beta_sha}" -eq 40 ] ||
  refuse "Beta's served commit not read" \
    "Beta's /health gave a value that is not a full 40-character commit sha. Read beta's /health, then dispatch again."

git cat-file -e "${beta_sha}^{commit}" 2>/dev/null ||
  refuse "Beta's served commit is not in this checkout" \
    "Beta serves ${beta_sha}, which this checkout does not have, so the migrations between it and the commit being deployed cannot be compared."

git merge-base --is-ancestor "${beta_sha}" "${deploying}" 2>/dev/null ||
  refuse "Beta's served commit is not in main's history" \
    "Beta serves ${beta_sha}, which is not an ancestor of the commit being deployed, so the migrations between them cannot be compared."

if ! changed="$(git diff --name-only "${beta_sha}" "${deploying}" -- alembic/versions 2>/dev/null)"; then
  refuse "Migrations could not be compared" \
    "git could not compare alembic/versions between beta's ${beta_sha} and the commit being deployed."
fi

if [ -n "${changed}" ]; then
  echo "Migration files that differ between beta's ${beta_sha} and the commit being deployed:"
  printf '%s\n' "${changed}"
  refuse "Main has a migration beta has not run" \
    "The MCP app shares beta's database and runs no migration of its own. Promote main to beta first (a promotion carrying a migration needs xian's word), then dispatch this job again."
fi

echo "No migration differs between beta's ${beta_sha} and the commit being deployed."
