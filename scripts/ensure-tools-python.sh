#!/usr/bin/env bash
# ensure-tools-python.sh: the cohort's tools Python (issue 2833). Verifies, builds, and installs
# the `python3` shim that makes bare python3 run it.
#
# Why: at 06:04 on 12-25 a Homebrew upgrade (Ollama -> mlx -> python@3.15) relinked
# /opt/homebrew/bin/python3 to 3.15, which had no PyYAML. mail4.py, main-ci-status.sh and the
# promote precheck stopped for every seat, and Pard's mail-wake job read UNMEASURABLE. The tools
# had run on whichever Python Homebrew linked, with packages pip-installed into it by hand. This
# script gives them a venv the cohort owns, pinned in scripts/tools-python-requirements.txt.
#
# Shape follows scripts/ensure-pytest-env.sh: verify by default and build only with --build
# (Pard's step), in a staging folder moved into place only when whole. Env key =
# sha256(requirements)[0:12], so a changed list builds a new env and the old one is superseded.
# One difference: verify IMPORTS every listed module. A venv whose base Python Homebrew has
# since removed still has a bin/python3 file, so `-x` alone would read ARMED on a dead env.
#
# Concept: docs/internal/operations/tools-python.md. Owner: CIO. Review: 2027-03-25.
#
# Usage:
#   scripts/ensure-tools-python.sh                 # verify: print the interpreter path, exit 0;
#                                                  #   or print the failure on stderr, exit 1
#   scripts/ensure-tools-python.sh --build         # Pard: build the env if needed, point the
#                                                  #   stable link at it, verify, print, exit 0
#   scripts/ensure-tools-python.sh --install-shim  # Pard: put scripts/tools-python3-shim.sh at
#                                                  #   ~/.local/bin/python3 (refuses to replace a
#                                                  #   file that is not the shim)
#
# Paths: envs and the stable link `tools-python` under ${XDG_CACHE_HOME:-~/.cache}/piper-morgan,
# beside the pytest and ruff envs. The base interpreter is python<minor> from the requirements
# file's `# python:` line, at /opt/homebrew/opt/python@<minor> (that path survives patch
# upgrades). Keep that formula installed on request, or `brew autoremove` may delete it.
set -u

top="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "ensure-tools-python: not in a repo" >&2; exit 1; }
req="$top/scripts/tools-python-requirements.txt"
shim_src="$top/scripts/tools-python3-shim.sh"
[ -f "$req" ] || { echo "ensure-tools-python: $req missing" >&2; exit 1; }

minor="$(grep -m1 -E '^# python: 3\.[0-9]+$' "$req" | grep -oE '3\.[0-9]+')"
[ -n "$minor" ] || { echo "ensure-tools-python: no '# python: 3.N' line in $req" >&2; exit 1; }
imports="$(grep -oE '# import: [A-Za-z_][A-Za-z0-9_]*' "$req" | awk '{print $3}' | paste -sd, -)"
[ -n "$imports" ] || { echo "ensure-tools-python: no '# import:' names in $req" >&2; exit 1; }

key="$(shasum -a 256 "$req" | cut -c1-12)"
base="${XDG_CACHE_HOME:-$HOME/.cache}/piper-morgan"
env="$base/tools-py${minor}-${key}"
link="$base/tools-python"
shim_dst="${PIPER_TOOLS_SHIM_PATH:-$HOME/.local/bin/python3}"
shim_marker="tools-python3-shim.sh"

verify() {  # $1: interpreter. Prints nothing; returns 0 only if every listed module imports.
  [ -x "$1" ] && "$1" -I -c "import $imports" >/dev/null 2>&1
}

case "${1:-}" in
  "")
    py="$link/bin/python3"
    if [ "$(readlink "$link" 2>/dev/null)" != "$env" ]; then
      echo "ensure-tools-python: $link does not point at the current env $env (requirements changed, or never built). Fix: --build (Pard)." >&2
      exit 1
    fi
    if verify "$py"; then echo "$py"; exit 0; fi
    echo "ensure-tools-python: $py cannot import $imports (base Python removed, or a broken install). Fix: --build (Pard)." >&2
    exit 1
    ;;
  --build)
    py="$env/bin/python3"
    if ! verify "$py"; then
      interp="/opt/homebrew/opt/python@${minor}/bin/python${minor}"
      [ -x "$interp" ] || interp="$(command -v "python${minor}" 2>/dev/null)"
      if [ -z "$interp" ] || [ ! -x "$interp" ]; then
        echo "ensure-tools-python --build: no python${minor} at /opt/homebrew/opt/python@${minor} or on PATH. Install python@${minor} (Pard)." >&2
        exit 1
      fi
      mkdir -p "$base" || exit 1
      # Build in a staging folder, moved into place only when whole (as ensure-pytest-env.sh).
      # The move leaves console scripts and bin/activate naming the staging path, so they don't
      # run after it (pip runs here, before the move). After it, only bin/python3 is an entry:
      # run pip as `python3 -m pip` (2848).
      stage="$base/.building-tools-py${minor}-${key}-$$"
      echo "ensure-tools-python: building $env from $req with $interp (staging $stage)..." >&2
      if ! "$interp" -m venv "$stage" >/dev/null 2>&1 \
         || ! "$stage/bin/pip" install -q --require-hashes -r "$req" >/dev/null 2>&1 \
         || ! "$stage/bin/pip" check >/dev/null 2>&1 \
         || ! verify "$stage/bin/python3"; then
        echo "ensure-tools-python --build: install, pip check or import check failed. Nothing was put in place; staging folder: $stage." >&2
        exit 1
      fi
      # A dead env at the final path (its base Python gone) is moved aside, not deleted.
      [ -e "$env" ] && mv "$env" "$env.dead-$$"
      mv "$stage" "$env" || { echo "ensure-tools-python --build: could not move $stage to $env." >&2; exit 1; }
    fi
    ln -sfn "$env" "$link" || { echo "ensure-tools-python --build: could not point $link at $env." >&2; exit 1; }
    if verify "$link/bin/python3"; then echo "$link/bin/python3"; exit 0; fi
    echo "ensure-tools-python --build: built, but $link/bin/python3 does not import $imports." >&2
    exit 1
    ;;
  --install-shim)
    if [ -e "$shim_dst" ] && ! grep -q "$shim_marker" "$shim_dst" 2>/dev/null; then
      echo "ensure-tools-python --install-shim: $shim_dst exists and is not the shim; not replacing it." >&2
      exit 1
    fi
    mkdir -p "$(dirname "$shim_dst")" || exit 1
    cp "$shim_src" "$shim_dst" && chmod 755 "$shim_dst" || exit 1
    echo "$shim_dst"
    exit 0
    ;;
  *)
    echo "usage: scripts/ensure-tools-python.sh [--build | --install-shim]" >&2
    exit 2
    ;;
esac
