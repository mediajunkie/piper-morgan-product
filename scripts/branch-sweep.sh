#!/usr/bin/env bash
# branch-sweep.sh: delete remote branches whose work is all on main; list old ones whose work is not.
#
# Run weekly by .github/workflows/branch-sweep.yml, and by hand with --dry-run.
# Concept: docs/internal/operations/branch-sweep.md (the one-time sweep of 2026-12-03 is in dev/2026/12/03/branch-sweep/)
# Ruled: xian's yes 2026-12-04 (Exec 01M90ZSNY5), on CIO's plan 01M8Y99M0B and its addenda.
#
# The rule, per branch on origin (main and the default branch are never touched):
#   1. Skipped if it is the head of an open pull request, or is named in .github/branch-keep.txt.
#   2. Skipped if its tip commit is younger than FLOOR_DAYS (14).
#   3. DELETED if `git cherry origin/main origin/<branch>` prints no "+" line: every commit's
#      change is already on main (by content, not ancestry: landings here are rebased, so an
#      ancestry check would call most landed branches unmerged).
#   4. LISTED, never deleted, if some work is not on main and the tip is older than LIST_DAYS (30).
#
# Any git or gh error stops the run with a non-zero exit. A failed content check must never be
# read as "no + lines" (12-04: a missing `timeout` binary made every check print nothing, and an
# unguarded count read 0 for all 15 branches). So each check's exit status is tested before its
# output is counted.
#
# Output: a Markdown report on stdout (deleted, with tip SHAs; listed; counts). The workflow posts
# it to the standing issue. Branch names outside the cohort's own prefixes (the list in named()
# below, every pattern on origin on 2026-12-04) are shown as "outside branch" with the tip SHA
# only: a name can carry an outside person's name, and this repo is public (CLAUDE.md hard rule 8).
# The tip's author can't decide it: a contributor's branch can be tipped by the cohort's account.
# A new cohort prefix shows as "outside branch" until it is added here (the safe direction).
#
# Usage: scripts/branch-sweep.sh [--dry-run]
# Exit: 0 = ran (whatever it found), 2 = usage, other = a git or gh error (nothing after it ran).
# CIO, 2026-12-04.

set -euo pipefail

FLOOR_DAYS=14
LIST_DAYS=30
KEEP_FILE=".github/branch-keep.txt"
REPO="${GITHUB_REPOSITORY:-mediajunkie/piper-morgan-product}"
DRY=0
case "${1:-}" in
  --dry-run) DRY=1 ;;
  "") ;;
  *) echo "usage: $0 [--dry-run]" >&2; exit 2 ;;
esac

# Cohort prefixes whose names are safe to print. Anything else prints as an outside branch.
named() {
  case "$1" in
    claude/*|lead/*|cio/*|pa/*|pard/*|ci/*|wip/*|ops/*|experiment/*|verification/*|\
    fix/*|feat/*|feature/*|docs/*|chore/*|claude-md-*|test-coverage-*|pm-0*|\
    xian-*|demo-*|main-*|preserve-*|gh-pages|master|flyio-*) printf '`%s`' "$1" ;;
    *) printf 'outside branch' ;;
  esac
}

git fetch --quiet --prune origin '+refs/heads/*:refs/remotes/origin/*'
default_branch=$(gh api "repos/$REPO" --jq .default_branch)

keep=()
if [ -f "$KEEP_FILE" ]; then
  while IFS= read -r line; do
    name="${line%%#*}"
    name="$(printf '%s' "$name" | tr -d '[:space:]')"
    [ -n "$name" ] && keep+=("$name")
  done < "$KEEP_FILE"
fi

pr_heads=$(gh pr list --repo "$REPO" --state open --limit 500 --json headRefName,isCrossRepository \
  --jq '.[] | select(.isCrossRepository | not) | .headRefName')

mode_word="deleted"; if [ $DRY = 1 ]; then mode_word="would delete"; fi
now=$(date +%s)
deleted=(); listed=(); skipped_keep=0; skipped_pr=0; skipped_young=0; kept_unlanded_young=0; total=0

while IFS= read -r ref; do
  b="${ref#refs/remotes/origin/}"
  [ "$b" = "HEAD" ] && continue
  [ "$b" = "main" ] && continue
  [ "$b" = "$default_branch" ] && continue
  total=$((total + 1))

  in_keep=0
  for k in ${keep[@]+"${keep[@]}"}; do [ "$k" = "$b" ] && in_keep=1; done
  if [ $in_keep = 1 ]; then skipped_keep=$((skipped_keep + 1)); continue; fi
  if printf '%s\n' "$pr_heads" | grep -qxF -- "$b"; then skipped_pr=$((skipped_pr + 1)); continue; fi

  tip=$(git rev-parse "refs/remotes/origin/$b")
  ts=$(git log -1 --format=%ct "$tip")
  age=$(( (now - ts) / 86400 ))
  if [ "$age" -lt "$FLOOR_DAYS" ]; then skipped_young=$((skipped_young + 1)); continue; fi

  # Exit status checked first; only then is the output counted.
  if ! out=$(git cherry origin/main "refs/remotes/origin/$b"); then
    echo "branch-sweep: git cherry failed on a branch (tip $tip); stopping" >&2
    exit 3
  fi
  plus=$(printf '%s\n' "$out" | grep -c '^+' || true)

  if [ "$plus" = 0 ]; then
    if [ $DRY = 0 ]; then
      git push --quiet origin --delete "$b"
    fi
    line="$(named "$b") tip \`$tip\`, ${age}d old"
    # The restore record goes to stderr as each deletion happens (Arch 01M911CSYG): if a later
    # deletion fails and set -e ends the run, the report below is never printed, and the run log
    # must still hold every tip already deleted.
    echo "branch-sweep: $mode_word $line" >&2
    deleted+=("$line")
  elif [ "$age" -ge "$LIST_DAYS" ]; then
    listed+=("$(named "$b") tip \`$tip\`, ${age}d old, $plus commit(s) not on main")
  else
    kept_unlanded_young=$((kept_unlanded_young + 1))
  fi
done < <(git for-each-ref --format='%(refname)' refs/remotes/origin/)

mode="deleted"; head="Deleted"
if [ $DRY = 1 ]; then mode="would delete (dry run)"; head="Would delete (dry run)"; fi
echo "## Branch sweep, $(TZ=America/Los_Angeles date '+%Y-%m-%d %H:%M %Z')"
echo
echo "Branches on origin besides main: $total. ${#deleted[@]} $mode; ${#listed[@]} listed; skipped: $skipped_keep keep file, $skipped_pr open pull request, $skipped_young younger than ${FLOOR_DAYS}d; $kept_unlanded_young with work not on main and younger than ${LIST_DAYS}d."
echo
echo "### $head (all work on main; restore with \`git push origin <tip>:refs/heads/<name>\`)"
if [ ${#deleted[@]} = 0 ]; then echo "- none"; else printf -- '- %s\n' "${deleted[@]}"; fi
echo
echo "### Work not on main, older than ${LIST_DAYS}d (not deleted; its owner decides)"
if [ ${#listed[@]} = 0 ]; then echo "- none"; else printf -- '- %s\n' "${listed[@]}"; fi
echo
echo "To keep a landed branch, add its name to \`$KEEP_FILE\` with a reason."
