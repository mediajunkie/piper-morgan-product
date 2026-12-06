#!/usr/bin/env bash
# Issue 2523: the staging deploy, with ONE retry on exactly one Fly-side failure shape.
#
# xian's yes, 2026-12-05 (relayed by Exec, mail 01M94F52AV): one retry, only on Fly's
# "machine exited with non-zero status of -1" right after the release command finished
# clean, and only for staging. A real migration failure is never retried.
#
# THE SHAPE THAT IS RETRIED (seen 2026-11-20, 2026-12-03 and 2026-12-04; each time the
# next deploy passed): the release command's own process reports success,
#     Main child exited normally with code: 0
# and flyctl then fails the deploy with
#     ... exited with non-zero status of -1
# BOTH lines must be in the failed attempt's output.
#
# WHAT A REAL FAILURE LOOKS LIKE, and is NOT retried: the release command itself exits
# non-zero (alembic fails), so the output has no "Main child exited normally with code: 0";
# or the build fails; or the health checks fail; or the deploy times out. Any of those
# fails this step on the first attempt, exactly as before.
#
# Concept: docs/internal/operations/deploy-environments-and-release-train.md (the section on issue 2523)
#
# THIS FILE IS PART OF THE DEPLOY PATH (HOST, 2026-12-05, mail 01M94GKD4X). The staging
# step runs it with the step's FLY_API_TOKEN in its environment, exactly as it runs the
# workflow's own lines. A change to this file is a deploy-path change under the review
# rule, the same as a change to .github/workflows/fly-deploy.yml: it is not routine, HOST
# reads it, and one that is not purely a tightening needs xian's yes (issue 2177). No
# mechanical guard enforces that; the rule does.
#
# NOT SEEN, AND A CLAIM RATHER THAN A TEST: a deploy that carries a real migration, whose
# release command exits 0 and then draws Fly's -1. The retry would run the release command
# again; alembic should find nothing left to do. That has not happened and is not tested.
#
# A second failure, of any shape, fails the step. Both attempts' output stays in the log.
# This script is used by the deploy-staging job only: never the promotion, never the MCP
# deploy. It reads no secret itself; flyctl reads FLY_API_TOKEN from the step's env.
set -uo pipefail

: "${GITHUB_SHA:?GITHUB_SHA must be set: the running app attests the commit it was built from}"

RELEASE_EXITED_CLEAN="Main child exited normally with code: 0"
FLY_STATUS_MINUS_ONE="exited with non-zero status of -1"

deploy_once() {
  # --build-arg PIPER_GIT_SHA is the whole point: the running app attests the commit it was
  # built from, with nobody typing `git rev-parse` by hand. The Dockerfile consumes it.
  flyctl deploy \
    --app piper-morgan-staging \
    --remote-only \
    --build-arg PIPER_GIT_SHA="${GITHUB_SHA}" \
    --wait-timeout 600 2>&1 | tee "$1"
  return "${PIPESTATUS[0]}"
}

first_log="$(mktemp)"
second_log="$(mktemp)"
trap 'rm -f "$first_log" "$second_log"' EXIT

deploy_once "$first_log"
first_status=$?
if [ "$first_status" -eq 0 ]; then
  exit 0
fi

if grep -qF "$RELEASE_EXITED_CLEAN" "$first_log" && grep -qF "$FLY_STATUS_MINUS_ONE" "$first_log"; then
  echo "::notice title=Staging deploy retried once (issue 2523)::The first attempt failed with Fly's status -1 after the release command exited 0. Retrying once. A second failure fails this step."
  deploy_once "$second_log"
  second_status=$?
  if [ "$second_status" -ne 0 ]; then
    echo "::error title=Staging deploy failed twice::The retry also failed (exit ${second_status}). Not retried again."
  fi
  exit "$second_status"
fi

echo "Staging deploy failed (exit ${first_status}) and it is not the Fly status -1 shape, so it is not retried."
exit "$first_status"
