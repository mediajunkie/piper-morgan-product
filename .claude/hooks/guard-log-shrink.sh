#!/usr/bin/env bash
# guard-log-shrink.sh — PreToolUse (Bash): refuse a `git commit` that makes a staged session log shorter than at HEAD.
# Concept: docs/internal/operations/hooks-registry.md (row for this hook); memory-only rules review section 3.
# Logic: guard_log_shrink.py (one `git diff --cached --numstat` per commit call).
#
# Cost:    one bash `case` per Bash call; Python and one git call only when the command holds "commit".
# Benefit: none yet: measuring (prevention guard).
# Review:  2027-02-23 (next methodology audit).   Owner: CIO.
set -u
in="$(cat)"
case "$in" in *commit*) ;; *) exit 0 ;; esac
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/guard_log_shrink.py" ] || exit 0
printf '%s' "$in" | exec python3 -I "$here/guard_log_shrink.py"
