#!/usr/bin/env bash
# gh-limit-flag.sh — PostToolUse hook for Bash: warn when a gh listing returns exactly its limit.
# Concept: docs/internal/operations/hooks-registry.md (row for this hook). Logic: gh_limit_flag.py.
# Exit 2 shows the warning to the agent; the command already ran, so nothing is blocked.
DIR="$(cd "$(dirname "$0")" && pwd)"
exec python3 -I "$DIR/gh_limit_flag.py"
