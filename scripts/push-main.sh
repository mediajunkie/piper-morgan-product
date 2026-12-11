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
set -u
MAX=${MAX_RETRIES:-4}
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
  git fetch origin main || { echo "fetch failed" >&2; exit 1; }
  git merge --no-edit origin/main || {
    echo "merge conflict — resolve manually; NOT retrying" >&2
    exit 1
  }
done
echo "push failed after $MAX race retries" >&2
exit 1
