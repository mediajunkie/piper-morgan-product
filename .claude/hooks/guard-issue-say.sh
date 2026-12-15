#!/usr/bin/env bash
# guard-issue-say.sh — PreToolUse (Bash): refuse a raw `gh issue comment` or `gh issue close`.
# Concept: docs/internal/operations/hooks-registry.md (row for this hook); root-cause proposal item 8.
# Logic: guard_issue_say.py. The route is scripts/issue-say.py, which runs mail4's checks on the body
# and then calls gh itself (a script's own gh call is not a Bash tool call, so this never sees it).
#
# Cost:    one bash `case` per Bash call; Python only when the command holds "gh" and "issue".
# Benefit: none yet: measuring (prevention guard).
# Review:  2027-01-14.   Owner: CIO.
set -u
in="$(cat)"
case "$in" in *issue*) ;; *) exit 0 ;; esac
case "$in" in *gh*) ;; *) exit 0 ;; esac
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/guard_issue_say.py" ] || exit 0
printf '%s' "$in" | exec python3 -I "$here/guard_issue_say.py"
