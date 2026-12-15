#!/usr/bin/env bash
# push-main.sh — push HEAD to origin/main with fetch-merge-retry on races.
#
# Born from the 360 (2026-08-15): on busy days plain `git push origin
# HEAD:main` races other agents 3+ times/day; mail-send.sh auto-retries but
# code pushes didn't. Same discipline as mail-send v3: rebuild on the new tip,
# retry, bounded attempts, never force.
#
# Concept: docs/internal/operations/canonical-ops-recipes.md §5 (the canonical push
# wrapper; CLAUDE.md's raw `git push origin HEAD:main` is the same command without
# the retry). Test: scripts/test-push-main.sh. Canonical since 2026-10-14 (Lead, CIO methodology audit R9); the
# earlier wrappers safe-push.sh / commit.sh / pull.sh / preserve.sh were retired then.
#
# Issue 2645 (HOST, 2026-12-12): `push-main.sh --suite-result FILE` ties a landing to a full-suite
# run. FILE is the saved output of `scripts/run-sweep.sh full`. Before anything is pushed it must
# (1) open with run-sweep's "run-sweep full: commit=<sha> dirty=0" line, (2) name a commit that is
# in the history being pushed, and (3) pass scripts/check_fullsuite_backlog.py. Any miss exits 2
# and pushes nothing. Without the option the script behaves as before.
#
# Issue 2685 (HOST 01M9W55RFD, Arch 01M9W5MCCQ): `push-main.sh --landed <branch>` lands HEAD as the
# squash of <branch> and records it, so the weekly branch sweep can delete the branch later
# (git cherry can't match a squash). Before anything is pushed it checks that HEAD has one parent
# and that <branch>'s tip on origin, merged onto HEAD's parent, gives exactly HEAD's tree. Then it
# adds the trailer `Landed-Branch: <branch> <tip> role=<role>` to HEAD (role from the seat's
# `claude/<role>-cycle` branch). Any miss exits 2 and pushes nothing. The sweep re-runs the same
# tree check, so a trailer written any other way deletes nothing.
set -u
MAX=${MAX_RETRIES:-4}
SUITE_RESULT=""
LANDED=""
while [ $# -gt 0 ]; do
  case "$1" in
    --suite-result)
      SUITE_RESULT="${2:-}"
      [ -n "$SUITE_RESULT" ] || { echo "push-main: --suite-result needs a file; nothing pushed" >&2; exit 2; }
      shift 2 ;;
    --landed)
      LANDED="${2:-}"
      [ -n "$LANDED" ] || { echo "push-main: --landed needs a branch name; nothing pushed" >&2; exit 2; }
      shift 2 ;;
    *) echo "push-main: unknown argument '$1'; nothing pushed" >&2; exit 2 ;;
  esac
done
if [ -n "$SUITE_RESULT" ]; then
  refuse() { echo "push-main: suite result refused ($1); nothing pushed" >&2; exit 2; }
  [ -r "$SUITE_RESULT" ] || refuse "cannot read $SUITE_RESULT"
  STAMP=$(grep -m1 '^run-sweep full: commit=' "$SUITE_RESULT") || refuse "no 'run-sweep full: commit=' line, so what it ran on is unknown"
  RAN_ON=$(printf '%s' "$STAMP" | sed -E 's/^run-sweep full: commit=([0-9a-f]*) dirty=.*$/\1/')
  DIRTY=$(printf '%s' "$STAMP" | sed -E 's/^.* dirty=([0-9]*).*$/\1/')
  [ "${#RAN_ON}" = 40 ] || refuse "the commit in its first line is not a full hash"
  [ "$DIRTY" = 0 ] || refuse "it ran on a tree with $DIRTY uncommitted change(s)"
  git merge-base --is-ancestor "$RAN_ON" HEAD 2>/dev/null || refuse "it ran on ${RAN_ON:0:10}, which is not in the history being pushed"
  JUDGE="$(cd "$(dirname "$0")" && pwd)/check_fullsuite_backlog.py"
  if ! JOUT=$(python3 "$JUDGE" "$SUITE_RESULT" 2>&1); then
    printf '%s\n' "$JOUT" >&2
    refuse "the full-suite judge did not pass it"
  fi
  # Arch, 2026-12-12: the count keeps "commits added after the run" visible at every landing.
  # Nothing is enforced on it; a large number is the signal to run the suite again.
  echo "push-main: suite result accepted (ran on ${RAN_ON:0:10}, judge passed; $(git rev-list --count "$RAN_ON"..HEAD) commit(s) since the run)"
fi
# --landed runs after the suite check: that check names the commit the suite ran on, and the amend
# below gives HEAD a new hash with the same tree.
if [ -n "$LANDED" ]; then
  lrefuse() { echo "push-main: --landed $LANDED refused ($1); nothing pushed" >&2; exit 2; }
  git check-ref-format --branch "$LANDED" >/dev/null 2>&1 || lrefuse "not a branch name"
  # HOST 01M9W6NK78: a seat's stable cycle branch is not a feature branch; never record it landed.
  case "$LANDED" in claude/*-cycle) lrefuse "a claude/<role>-cycle branch is a seat's own branch, not landable" ;; esac
  CUR=$(git symbolic-ref --short -q HEAD) || lrefuse "HEAD is detached"
  case "$CUR" in
    claude/*-cycle) ROLE=${CUR#claude/}; ROLE=${ROLE%-cycle} ;;
    *) lrefuse "run it from your claude/<role>-cycle branch, which names the role; this is $CUR" ;;
  esac
  git fetch -q origin "+refs/heads/$LANDED:refs/remotes/origin/$LANDED" 2>/dev/null || lrefuse "no branch $LANDED on origin"
  LTIP=$(git rev-parse "refs/remotes/origin/$LANDED") || lrefuse "can't read its tip"
  NPAR=$(git rev-list --parents -n 1 HEAD | wc -w | tr -d ' ')
  [ "$NPAR" = 2 ] || lrefuse "HEAD is not a single-parent commit; squash the branch onto your cycle branch first"
  MT=$(git merge-tree --write-tree HEAD^ "$LTIP" 2>/dev/null) || lrefuse "its tip does not merge cleanly onto HEAD's parent"
  LTREE=$(git rev-parse 'HEAD^{tree}')
  [ "${MT%%$'\n'*}" = "$LTREE" ] || lrefuse "HEAD is not exactly ${LTIP:0:10}'s change; was the squash edited, or the branch pushed again since?"
  # Arch 01M9W6D0N5: the amend commits the index, so anything staged would ride into the landing
  # commit after the tree check passed. Refuse a staged index, and re-check the tree after the amend.
  git diff --cached --quiet || lrefuse "the index has staged changes; unstage them first"
  TRAILER="Landed-Branch: $LANDED $LTIP role=$ROLE"
  if ! git log -1 --format=%B | grep -qxF "$TRAILER"; then
    git commit -q --amend --no-edit --trailer "$TRAILER" || lrefuse "could not add the trailer"
    [ "$(git rev-parse 'HEAD^{tree}')" = "$LTREE" ] || lrefuse "the amend changed HEAD's tree; reset to HEAD@{1}"
  fi
  echo "push-main: recorded $TRAILER"
fi
# 12-13 (CIO, after two Guard custody reds in one day): CI's check_custody_trailer.py reads every
# non-merge commit in the pushed range, so a guard branch landed by merge brings its own commits in,
# and each must carry `Custody-Read: <id>`; a trailer on the merge commit alone does not count. Run
# the same check here, before anything is pushed. A tree without the checker (an old checkout) skips.
CUSTODY="$(git rev-parse --show-toplevel 2>/dev/null)/scripts/check_custody_trailer.py"
if [ -f "$CUSTODY" ] && git rev-parse -q --verify origin/main >/dev/null; then
  COUT=$(python3 "$CUSTODY" origin/main..HEAD 2>&1); crc=$?
  if [ "$crc" -eq 1 ]; then
    printf '%s\n' "$COUT" >&2
    echo "push-main: REFUSED, nothing pushed: a guard commit above has no Custody-Read trailer, and CI's Guard custody would go red." >&2
    echo "push-main:   land the branch as one squash commit carrying the trailer, or add the trailer to each commit listed." >&2
    exit 2
  elif [ "$crc" -ne 0 ]; then
    echo "push-main: custody trailers NOT checked (rc $crc): $COUT" >&2
  fi
fi
# A race is only git's own rejection of the ref update: a "[rejected]" or "[remote rejected]" line
# naming fetch first, non-fast-forward or a ref lock, or a local tracking-ref lock after the push.
# Matching words anywhere in the output (the form before 2574) also matched a hook's own message
# ("behind", "fast-forward"), so a refused push looped as a "race" with the reason hidden.
is_race() {
  printf '%s\n' "$1" | grep -qE '^ ! \[(remote )?rejected\].*\((fetch first|non-fast-forward|cannot lock ref)|^error: update_ref failed.*cannot lock ref'
}
for i in $(seq 1 "$MAX"); do
  if OUT=$(git push origin HEAD:main 2>&1); then
    echo "$OUT" | grep -E -- "->|up-to-date" | tail -1 || echo "pushed"
    exit 0
  fi
  if ! is_race "$OUT"; then
    # Not a race: surface the real error, never retry it. A pre-push hook refusal lands here: git
    # prints the hook's output and "failed to push some refs" with no [rejected] line, and nothing
    # changed on origin, so a retry would only run the hook again (2574).
    echo "push refused, not a race (a pre-push hook refusal or another error); not retrying. Output:" >&2
    echo "$OUT" >&2
    exit 1
  fi
  echo "push race (attempt $i/$MAX) — fetching + merging origin/main…" >&2
  # Each step names itself and shows git's own message. "Merge conflict" only when git left
  # unmerged paths: on 12-13 a merge that failed because the repo wasn't a work tree was reported
  # as a conflict, and sent the reader looking for one (Lead 01M9RF7K8G, 2673).
  FOUT=$(git fetch origin main 2>&1) || { echo "push-main: fetch failed; NOT retrying. git said:" >&2; echo "$FOUT" >&2; exit 1; }
  if ! MOUT=$(git merge --no-edit origin/main 2>&1); then
    UNMERGED=$(git diff --name-only --diff-filter=U 2>/dev/null)
    if [ -n "$UNMERGED" ]; then
      echo "push-main: merge conflict in: $(echo "$UNMERGED" | tr '\n' ' ')— resolve manually; NOT retrying" >&2
    else
      echo "push-main: merge failed, not a conflict (no unmerged paths); NOT retrying. git said:" >&2
    fi
    echo "$MOUT" >&2
    exit 1
  fi
done
echo "push failed after $MAX race retries" >&2
exit 1
