#!/usr/bin/env bash
# guard-inbox-cut.sh — PreToolUse (Bash): refuse an inbox listing cut by head, tail, sed -n, grep -m or awk NR.
# Concept: docs/internal/operations/hooks-registry.md (row for this hook); root-cause proposal item 6.
# Logic: guard_inbox_cut.py. Exit 2 + reason on STDERR refuses the command.
#
# Cost:    one bash `case` per Bash call; Python only when the command names an inbox.
# Benefit: none yet: measuring (prevention guard; no catches is the goal).
# Review:  2027-01-14.   Owner: CIO.
set -u
in="$(cat)"
case "$in" in *inbox*) ;; *) exit 0 ;; esac
case "$in" in *head*|*tail*|*sed*|*grep*|*awk*) ;; *) exit 0 ;; esac
# Fail OPEN if the logic file is missing: a broken guard must not wedge Bash.
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/guard_inbox_cut.py" ] || exit 0
printf '%s' "$in" | exec python3 -I "$here/guard_inbox_cut.py"
