#!/usr/bin/env bash
# guard-heredoc-backticks.sh — PreToolUse (Bash): refuse an unquoted heredoc whose body holds an
# unescaped backtick, which the shell runs as a command.
# Concept: docs/internal/operations/hooks-registry.md (index); see the row for this hook.
#
# 2026-12-04: Pard wrote a memo through `cat <<EOF`; a backticked `limactl … delete piper-clean` in
# the prose ran and deleted the VM (HOST 01M918XPR9). Any seat writes memos, log entries and issue
# bodies through heredocs, so the same text can run in any seat's shell.
#
# Refuses: <<WORD / <<-WORD (unquoted) with a ` not preceded by \ anywhere in the body.
# Allows: <<'WORD', <<"WORD", <<\WORD (bodies don't expand); $(...) in any body; <<< here-strings.
# Does NOT see: backticks inside a double-quoted string ("…`x`…"), which also run; a heredoc inside
# a script file. Python and node heredocs are judged like any other (quote them anyway).
#
# Cost:    one bash `case` per Bash call; Python only when the command has both << and a backtick.
# Benefit: measuring (prevention guard).
# Review:  2026-12-18.   Owner: CIO.
# Exit 2 + reason on STDERR (only stderr reaches the agent). Fails OPEN on its own errors.
set -u
in="$(cat)"
case "$in" in *'<<'*) ;; *) exit 0 ;; esac
case "$in" in *'`'*) ;; *) exit 0 ;; esac
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/guard_heredoc_backticks.py" ] || exit 0
printf '%s' "$in" | python3 "$here/guard_heredoc_backticks.py"
rc=$?
[ "$rc" = 2 ] && exit 2
exit 0
