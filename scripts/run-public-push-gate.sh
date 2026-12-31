#!/usr/bin/env bash
# run-public-push-gate.sh: run the public-push gate (row 8) at a pinned commit of its home clone.
# Called by scripts/git-hooks/pre-push with the hook's stdin (issue 2926).
# Concept: docs/internal/operations/hooks-registry.md (section 4, the pre-push row)
#
# The gate's source stays in its home repo; this repo carries only the commit id. Both files are
# taken from git history at that commit into a fresh temporary folder and run from there, so what
# runs is exactly what was reviewed, whatever sits on disk in the clone.
#
# Exit 0 lets the push through, 1 stops it. The rule and its account live with the gate, in its private docs.
set -u

PIN=0b1cccb82bbc36c6f939c919e8fa7a647b896c28
CLONE="$HOME/Development/mediajunkie"
REPO=mediajunkie/piper-morgan-product
FILES="public-push-gate.py check-public-push-paths.py"
UNMEASURED="$HOME/.local/state/public-push-gate/unmeasured.tsv"
ZERO=0000000000000000000000000000000000000000

input="$(cat)"
top="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "public-push-gate: STOPPED, not in a work tree." >&2; exit 1; }
# Drop the hook's git variables, so `git -C <clone>` reads the clone and nothing else.
for v in $(git rev-parse --local-env-vars); do unset "$v"; done
cd "$top" || exit 1

cannot_measure() {
  local why="$1" t lsha rref rsha n=0
  t="$(python3 -c 'from datetime import datetime; print(datetime.now().astimezone().isoformat(timespec="minutes"))')"
  mkdir -p "$(dirname "$UNMEASURED")"
  while read -r _ lsha rref rsha; do
    [ "$rref" = "refs/heads/main" ] || continue
    [ "$lsha" = "$ZERO" ] && continue
    if [ "$rsha" = "$ZERO" ]; then set -- "$lsha" --not --remotes; else set -- "$rsha..$lsha"; fi
    for c in $(git rev-list --no-merges "$@" 2>/dev/null); do
      printf '%s\tpiper-morgan-product\t%s\t%s\n' "$t" "${c:0:10}" "$why" >> "$UNMEASURED"
      n=$((n + 1))
    done
  done <<< "$input"
  echo "public-push-gate: WARNING, NOT MEASURED ($why). Push allowed; $n commit(s) recorded for the daily report." >&2
  exit 0
}

[ -d "$CLONE" ] && git -C "$CLONE" rev-parse --git-dir >/dev/null 2>&1 || cannot_measure "gate clone missing at $CLONE"
git -C "$CLONE" cat-file -e "$PIN^{commit}" 2>/dev/null || cannot_measure "pinned gate commit ${PIN:0:10} missing from $CLONE"

tmp="$(mktemp -d "${TMPDIR:-/tmp}/piper-push-gate.XXXXXX")" || { echo "public-push-gate: STOPPED, no temporary folder." >&2; exit 1; }
trap 'rm -rf "$tmp"' EXIT
for f in $FILES; do
  git -C "$CLONE" show "$PIN:scripts/$f" > "$tmp/$f" 2>/dev/null || {
    echo "public-push-gate: STOPPED, scripts/$f is missing at the pinned commit ${PIN:0:10}. Tell CIO and HOST." >&2
    exit 1
  }
done
printf '%s\n' "$input" | python3 "$tmp/public-push-gate.py" "$REPO"
