#!/usr/bin/env bash
# Hermetic test for scripts/run-public-push-gate.sh (issue 2926). HOME points at a scratch folder.
# Usage: scripts/git-hooks/test-public-push-gate.sh   (from the repo root)
# Concept: docs/internal/operations/hooks-registry.md (section 4, the pre-push row)
set -u
RUN="$(pwd)/scripts/run-public-push-gate.sh"
pass=0; fail=0
ok()  { echo "PASS $1"; pass=$((pass+1)); }
bad() { echo "FAIL $1"; fail=$((fail+1)); }
H="$(mktemp -d "${TMPDIR:-/tmp}/ppg-test.XXXXXX")"; trap 'rm -rf "$H"' EXIT
R="$H/repo"; git init -q "$R"; cd "$R" || exit 1
git config user.email t@example.invalid; git config user.name t
for i in 1 2 3; do echo "$i" > f; git add f; git commit -qm "c$i"; done
TIP=$(git rev-parse HEAD); BASE=$(git rev-parse HEAD~2)
UM="$H/.local/state/public-push-gate/unmeasured.tsv"

out=$(echo "refs/heads/x $TIP refs/heads/main $BASE" | HOME="$H" bash "$RUN" 2>&1); rc=$?
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "NOT MEASURED (gate clone missing" && ok "G1 no clone" || bad "G1 rc=$rc: $out"
[ "$(grep -c 'gate clone missing' "$UM" 2>/dev/null)" = 2 ] && ok "G1 recorded" || bad "G1 list: $(cat "$UM" 2>/dev/null)"

rm -f "$UM"
out=$(echo "refs/heads/x $TIP refs/heads/feature $BASE" | HOME="$H" bash "$RUN" 2>&1); rc=$?
[ $rc -eq 0 ] && [ ! -s "$UM" ] && ok "G2 not main" || bad "G2 rc=$rc: $out"

mkdir -p "$H/Development"; git init -q "$H/Development/mediajunkie"
out=$(echo "refs/heads/x $TIP refs/heads/main $BASE" | HOME="$H" bash "$RUN" 2>&1); rc=$?
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "NOT MEASURED (pinned gate commit" && ok "G3 no pinned commit" || bad "G3 rc=$rc: $out"
[ "$(grep -c 'pinned gate commit' "$UM" 2>/dev/null)" = 2 ] && ok "G3 recorded" || bad "G3 list: $(cat "$UM" 2>/dev/null)"

grep -qE '^PIN=[0-9a-f]{40}$' "$RUN" && ok "G4 the pin is a full 40-character commit id" || bad "G4 pin: $(grep '^PIN=' "$RUN")"

echo "RESULT: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
