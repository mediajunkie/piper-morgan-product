#!/usr/bin/env bash
# guard-issue-edit-body.sh — PreToolUse (Bash): refuse `gh issue edit --body-file F` when F is missing or empty.
# Concept: docs/internal/operations/hooks-registry.md (row for this hook); memory-only rules review section 3.
# Logic: guard_issue_edit_body.py (stats the file's size; never reads it).
#
# Cost:    one bash `case` per Bash call; Python only when the command holds "issue" and "edit".
# Benefit: none yet: measuring (prevention guard).
# Review:  2027-02-23 (next methodology audit).   Owner: CIO.
set -u
in="$(cat)"
case "$in" in *issue*) ;; *) exit 0 ;; esac
case "$in" in *edit*) ;; *) exit 0 ;; esac
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/guard_issue_edit_body.py" ] || exit 0
printf '%s' "$in" | exec python3 -I "$here/guard_issue_edit_body.py"
