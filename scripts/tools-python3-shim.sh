#!/bin/sh
# tools-python3-shim.sh: installed as ~/.local/bin/python3 by
# `scripts/ensure-tools-python.sh --install-shim` (issue 2833). ~/.local/bin comes first on
# every seat's PATH and on the PATH of the launchd jobs that need third-party modules, so
# bare `python3` and every `#!/usr/bin/env python3` script there runs the cohort's tools
# venv, not whichever Python Homebrew last linked as python3 (12-25: an Ollama upgrade moved
# it to 3.15, which had no yaml). Not every launchd job: a plist whose PATH starts
# /opt/homebrew/bin gets Homebrew's python3. A job that imports a third-party module must
# put ~/.local/bin first itself (Pard's 12-27 survey of the com.xian LaunchAgents).
#
# The venv is reached through a stable link that --build points at the current keyed env.
# If it is missing, say so on stderr and fall back to Homebrew's python3, so a caller gets
# the real error (an ImportError) and a line naming the fix, never silence.
# Concept: docs/internal/operations/tools-python.md. Owner: CIO. Review: 2027-03-25.
TOOLS_PY="${PIPER_TOOLS_PYTHON:-$HOME/.cache/piper-morgan/tools-python/bin/python3}"
if [ -x "$TOOLS_PY" ]; then
  exec "$TOOLS_PY" "$@"
fi
echo "python3 shim: the tools venv is missing ($TOOLS_PY); falling back to Homebrew's python3. Fix: scripts/ensure-tools-python.sh --build (Pard)." >&2
exec /opt/homebrew/bin/python3 "$@"
