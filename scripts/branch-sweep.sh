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
#   4. Also DELETED, when git cherry finds work not on main, if the branch LANDED BY SQUASH (2685;
#      HOST 01M9W55RFD): a commit on origin/main carries `Landed-Branch: <name> <tip> role=<role>`,
#      written by `scripts/push-main.sh --landed <name>`, and all of these hold: the branch's tip is
#      still <tip>; the landing commit is an ancestor of origin/main; and the branch's prefix is the
#      recording role's (`<role>/` or `claude/<role>-`), so a seat can nominate only its own
#      branches; and the landing commit really holds the branch's change (one parent, and the
#      tip merged onto that parent gives the commit's tree), so a forged trailer deletes nothing. A squash is one commit for several, or main has since changed the same lines, so
#      git cherry alone never clears these, and squash is how a guard change must land.
#      A recorded branch whose tip has MOVED since is kept and shown in its own list, never silently.
#      Since 12-30 (Exec 01MB57GJ5M, HOST 01MB57AP56) the record may also be the squash commit's own
#      `Squash of <branch> at <sha>` line, when the branch has no Landed-Branch record and its tip starts
#      with that sha; the role is the branch's prefix. The tree check is the same and the only proof.
#   5. LISTED, never deleted, if some work is not on main and the tip is older than LIST_DAYS (30).
#   At most MAX_DELETE (25) deletions a run; any more are listed as held, for the next run.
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
MAX_DELETE="${BRANCH_SWEEP_MAX_DELETE:-25}"
# Where the landing records are read. Always origin/main in the workflow; a test may point it at
# another ref to check that a record whose commit is not on main is refused.
RECORDS_REF="${BRANCH_SWEEP_RECORDS_REF:-origin/main}"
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

# Landing records, newest first: "<name> <tip> <role> <landing commit>" per line. A malformed
# trailer is skipped, never guessed at.
landed=$(git log "$RECORDS_REF" --grep='^Landed-Branch: ' --format='@@%H%n%B' | awk '
  /^@@/ { c = substr($0, 3); next }
  /^Landed-Branch: / {
    n = $2; t = $3; r = $4; sub(/^role=/, "", r)
    if (length(t) == 40 && t ~ /^[0-9a-f]+$/ && r ~ /^[a-z]+$/ && n != "") print n, t, r, c
  }')
landed_record() { printf '%s\n' "$landed" | awk -v b="$1" '$1 == b { print; exit }'; }
# A squash's own message line, as most seats write it (Exec 01MB57GJ5M; HOST 01MB57AP56; Arch 01MB577HPD):
# `Squash of <branch> at <sha>` or `Squash of <branch> (<sha>[, <sha>...])`. Read only when the branch has
# no Landed-Branch record, and only a short sha (7 to 40 hex) that the branch's current tip starts with.
# The role is the branch's own prefix. It finds a record and proves nothing: the same landing_holds tree
# check below is the only proof, so a line naming a branch whose work isn't in that commit deletes nothing.
squashed=$(git log "$RECORDS_REF" --grep='^Squash of ' --format='@@%H%n%B' | awk '
  /^@@/ { c = substr($0, 3); next }
  /^Squash of / {
    n = $3; gsub(/[`,.;:()]/, "", n)
    rest = substr($0, index($0, $3) + length($3))
    while (match(rest, /[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]+/)) {
      h = substr(rest, RSTART, RLENGTH); rest = substr(rest, RSTART + RLENGTH)
      if (length(h) <= 40 && n != "") print n, h, c
    }
  }')
squash_record() {  # squash_record BRANCH TIP: "<name> <tip> <role> <commit>", or nothing
  local role
  case "$1" in claude/*-*) role=${1#claude/}; role=${role%%-*} ;; */*) role=${1%%/*} ;; *) return 0 ;; esac
  case "$role" in ''|*[!a-z]*) return 0 ;; esac
  printf '%s\n' "$squashed" | awk -v b="$1" -v t="$2" -v r="$role" \
    '$1 == b && index(t, $2) == 1 { print b, t, r, $3; exit }'
}
# The sweep re-checks the landing itself, so a trailer is honoured only where it is true (Arch
# 01M9W5MCCQ): the landing commit has one parent, and merging the branch's tip onto that parent
# gives exactly the landing commit's tree, the test push-main.sh runs before it writes the trailer.
# A merge commit, a conflict or any other tree is not a delete.
landing_holds() {  # landing_holds COMMIT TIP
  local parents mt rc=0
  parents=$(git rev-list --parents -n 1 "$1" | wc -w | tr -d ' ')
  [ "$parents" = 2 ] || return 1
  mt=$(git merge-tree --write-tree "$1^" "$2" 2>/dev/null) || rc=$?
  [ "$rc" = 0 ] || return 1
  [ "${mt%%$'\n'*}" = "$(git rev-parse "$1^{tree}")" ]
}
role_owns() {  # role_owns ROLE BRANCH
  case "$2" in "$1"/*|claude/"$1"-*) return 0 ;; *) return 1 ;; esac
}

mode_word="deleted"; if [ $DRY = 1 ]; then mode_word="would delete"; fi
now=$(date +%s)
deleted=(); listed=(); moved=(); refused=(); held=(); skipped_keep=0; skipped_cycle=0; skipped_pr=0; skipped_young=0; kept_unlanded_young=0; total=0

while IFS= read -r ref; do
  b="${ref#refs/remotes/origin/}"
  [ "$b" = "HEAD" ] && continue
  [ "$b" = "main" ] && continue
  [ "$b" = "$default_branch" ] && continue
  total=$((total + 1))
  # HOST 01M9W6NK78: a seat's stable claude/<role>-cycle branch is never deleted, record or not.
  # The 14-day floor doesn't protect it: an idle seat's cycle branch has an old tip.
  case "$b" in claude/*-cycle) skipped_cycle=$((skipped_cycle + 1)); continue ;; esac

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

  how=""; shown=0
  if [ "$plus" != 0 ]; then
    rec=$(landed_record "$b"); via=""
    if [ -z "$rec" ]; then rec=$(squash_record "$b" "$tip"); [ -n "$rec" ] && via=" (its Squash of line)"; fi
    if [ -n "$rec" ]; then
      read -r _r_name r_tip r_role r_commit <<< "$rec"
      if ! role_owns "$r_role" "$b"; then
        refused+=("$(named "$b") tip \`$tip\`: its landing record names role \`$r_role\`, which does not own this prefix"); shown=1
      elif [ "$r_tip" != "$tip" ]; then
        moved+=("$(named "$b") tip \`$tip\`, ${age}d old: landed at \`$r_tip\` in \`${r_commit:0:10}\`, moved since"); shown=1
      elif ! git merge-base --is-ancestor "$r_commit" origin/main; then
        refused+=("$(named "$b") tip \`$tip\`: its landing commit \`${r_commit:0:10}\` is not on main"); shown=1
      elif ! landing_holds "$r_commit" "$tip"; then
        refused+=("$(named "$b") tip \`$tip\`: its landing commit \`${r_commit:0:10}\` does not hold this branch's change"); shown=1
      else
        how=", landed by squash in \`${r_commit:0:10}\`$via"
      fi
    fi
  fi

  if [ "$plus" = 0 ] || [ -n "$how" ]; then
    line="$(named "$b") tip \`$tip\`, ${age}d old$how"
    if [ "${#deleted[@]}" -ge "$MAX_DELETE" ]; then
      held+=("$line")
      continue
    fi
    if [ $DRY = 0 ]; then
      git push --quiet origin --delete "$b"
    fi
    # The restore record goes to stderr as each deletion happens (Arch 01M911CSYG): if a later
    # deletion fails and set -e ends the run, the report below is never printed, and the run log
    # must still hold every tip already deleted.
    echo "branch-sweep: $mode_word $line" >&2
    deleted+=("$line")
  elif [ "$shown" = 1 ]; then
    :  # already in the moved or refused list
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
echo "Branches on origin besides main: $total. ${#deleted[@]} $mode; ${#listed[@]} listed; ${#moved[@]} moved after landing; ${#refused[@]} landing record refused; ${#held[@]} held by the ceiling; skipped: $skipped_keep keep file, $skipped_pr open pull request, $skipped_cycle cycle branch, $skipped_young younger than ${FLOOR_DAYS}d; $kept_unlanded_young with work not on main and younger than ${LIST_DAYS}d."
echo
echo "### $head (all work on main; restore with \`git push origin <tip>:refs/heads/<name>\`)"
if [ ${#deleted[@]} = 0 ]; then echo "- none"; else printf -- '- %s\n' "${deleted[@]}"; fi
echo
echo "### Work not on main, older than ${LIST_DAYS}d (not deleted; its owner decides)"
if [ ${#listed[@]} = 0 ]; then echo "- none"; else printf -- '- %s\n' "${listed[@]}"; fi
if [ ${#moved[@]} != 0 ]; then
  echo
  echo "### Landed by squash, then moved (kept: the new commits are not on main)"
  printf -- '- %s\n' "${moved[@]}"
fi
if [ ${#refused[@]} != 0 ]; then
  echo
  echo "### Landing record refused (kept)"
  printf -- '- %s\n' "${refused[@]}"
fi
if [ ${#held[@]} != 0 ]; then
  echo
  echo "### Held by the run's ceiling of $MAX_DELETE deletions (next run)"
  printf -- '- %s\n' "${held[@]}"
fi
echo
echo "To keep a landed branch, add its name to \`$KEEP_FILE\` with a reason."
