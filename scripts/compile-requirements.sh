#!/usr/bin/env bash
# Concept: docs/internal/operations/python-requirements.md
# Compile requirements-runtime.txt (the image) and requirements.txt (development and CI:
# runtime plus dev), with hashes, from the .in files. It runs inside the base image the
# Dockerfile uses, so the resolution is the one the image installs. Issue 2578.
# pip-compile keeps the versions already in each .txt unless told to upgrade one.
#
# Usage: scripts/compile-requirements.sh [extra pip-compile args, e.g. --upgrade-package NAME]
# Needs Docker. Writes the two .txt files in the repo root; review the diff before committing.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
IMAGE="python:3.11-slim-bookworm"
EXTRA="$*"
docker run --rm -v "$PWD":/src -w /src "$IMAGE" bash -c "
  set -euo pipefail
  pip install -q --root-user-action=ignore 'pip==24.2' 'pip-tools==7.4.1'
  pip-compile -q --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url --no-header \
    --output-file requirements-runtime.txt $EXTRA requirements-runtime.in
  pip-compile -q --generate-hashes --allow-unsafe --strip-extras --no-emit-index-url --no-header \
    --output-file requirements.txt $EXTRA requirements.in
"
for pair in requirements-runtime.txt:requirements-runtime.in requirements.txt:requirements.in; do
  out="${pair%%:*}"; src="${pair##*:}"
  { printf '# Generated from %s by scripts/compile-requirements.sh, with hashes. Do not edit by hand.\n' "$src"
    cat "$out"; } > "$out.tmp" && mv "$out.tmp" "$out"
done
echo "compiled: requirements-runtime.txt requirements.txt"
