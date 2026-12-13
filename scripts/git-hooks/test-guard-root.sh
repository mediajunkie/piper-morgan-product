#!/usr/bin/env bash
# Synthetic test of item 10 step 3: under core.hooksPath=<clone>/scripts/git-hooks the hooks run the
# CLONE's guards against the SEAT's commit, and a GUARD_ROOT exported by the seat is ignored.
# Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 3)
# Usage: scripts/git-hooks/test-guard-root.sh
# Builds two scratch repos from this checkout's scripts/ and .claude/hooks/: a "clone" holding the
# real guards, and a "seat" whose own copies of the auto-close checker and the credential scan are
# replaced by ones that pass everything. No network call; the roster check is pointed at a missing
# hash file (it fails open, saying so). Exit 0 when every case passes, 1 otherwise.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export PIPER_ROSTER_HASHES="$T/no-such-hash-file.json"
pass=0 fail=0
ok() { pass=$((pass + 1)); echo "  ok   $1"; }
bad() { fail=$((fail + 1)); echo "  FAIL $1"; }

mk_repo() {
  mkdir -p "$1"
  git -C "$1" init -q -b main
  git -C "$1" config user.email t@example.invalid
  git -C "$1" config user.name t
  cp -R "$ROOT/scripts" "$1/scripts"
  mkdir -p "$1/.claude"
  cp -R "$ROOT/.claude/hooks" "$1/.claude/hooks"
  cp "$ROOT/.staged-credential-scan-baseline.txt" "$1/"
  git -C "$1" add -A
  git -C "$1" -c core.hooksPath=/dev/null commit -q -m "base"
}

CLONE="$T/clone"
SEAT="$T/seat"
mk_repo "$CLONE"
mk_repo "$SEAT"
printf 'import sys\nsys.exit(0)\n' > "$SEAT/scripts/check_autoclose_keywords.py"
printf 'import sys\nprint("seat copy: passes everything")\nsys.exit(0)\n' > "$SEAT/scripts/staged_credential_scan.py"
git -C "$SEAT" add -A
git -C "$SEAT" -c core.hooksPath=/dev/null commit -q -m "seat weakens its own guards"
git -C "$SEAT" config core.hooksPath "$CLONE/scripts/git-hooks"

commit() { # commit <message> [env assignments...]; prints output, returns git's code
  local msg="$1"
  shift
  (cd "$SEAT" && env "$@" git commit -q -m "$msg" 2>&1)
}

echo "== A: the clone's auto-close checker runs, not the seat's"
echo a > "$SEAT/a.txt"
git -C "$SEAT" add a.txt
out="$(commit "fix #12")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "BLOCKED by the commit-msg guard"; then ok "A refused"; else bad "A rc=$rc: $out"; fi

echo "== B: GUARD_ROOT exported by the seat is ignored"
out="$(commit "fix #12" GUARD_ROOT="$SEAT")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "BLOCKED by the commit-msg guard"; then ok "B refused"; else bad "B rc=$rc: $out"; fi

echo "== C: the clone's credential scan reads the SEAT's index"
git -C "$SEAT" reset -q
tok="$(python3 -c 'import secrets,string; a=string.ascii_letters+string.digits; print("gh"+"p_"+"".join(secrets.choice(a) for _ in range(36)))')"
printf 'k = "%s"\n' "$tok" > "$SEAT/b.py"
git -C "$SEAT" add b.py
out="$(commit "plain subject")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "staged_credential_scan"; then ok "C refused"; else bad "C rc=$rc: $out"; fi
git -C "$SEAT" reset -q
rm -f "$SEAT/b.py"

echo "== D: a plain commit still lands (the hooks don't refuse everything)"
git -C "$SEAT" add a.txt
out="$(commit "plain subject")"
rc=$?
if [ $rc -eq 0 ]; then ok "D committed"; else bad "D rc=$rc: $out"; fi

echo "== H: the two copies of the credential shape list must be staged byte for byte the same (2640)"
mkdir -p "$SEAT/services/infrastructure/logging"
cp "$SEAT/scripts/secret_shapes.py" "$SEAT/services/infrastructure/logging/secret_shapes.py"
printf '\n# a one-sided edit\n' >> "$SEAT/services/infrastructure/logging/secret_shapes.py"
git -C "$SEAT" add services/infrastructure/logging/secret_shapes.py
out="$(commit "plain subject")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "copies of the credential shape list differ"; then ok "H refused a one-sided edit"; else bad "H rc=$rc: $out"; fi
cp "$SEAT/scripts/secret_shapes.py" "$SEAT/services/infrastructure/logging/secret_shapes.py"
git -C "$SEAT" add services/infrastructure/logging/secret_shapes.py
out="$(commit "plain subject")"
rc=$?
if [ $rc -eq 0 ]; then ok "H committed equal copies"; else bad "H equal rc=$rc: $out"; fi

echo "== F: a guard file missing from the clone refuses the commit (HOST 01M9M5NSNC)"
mv "$CLONE/scripts/staged_credential_scan.py" "$T/scan.bak"
echo f > "$SEAT/f.txt"
git -C "$SEAT" add f.txt
out="$(commit "plain subject")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "guard file is missing"; then ok "F refused"; else bad "F rc=$rc: $out"; fi
mv "$T/scan.bak" "$CLONE/scripts/staged_credential_scan.py"

echo "== G: the auto-close checker missing from the clone refuses too"
mv "$CLONE/scripts/check_autoclose_keywords.py" "$T/ac.bak"
out="$(commit "plain subject")"
rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "guard file is missing"; then ok "G refused"; else bad "G rc=$rc: $out"; fi
mv "$T/ac.bak" "$CLONE/scripts/check_autoclose_keywords.py"
git -C "$SEAT" reset -q

echo "== E: the old route (.git/hooks) still runs the worktree's own copy, as before"
git -C "$SEAT" config --unset core.hooksPath
for h in pre-commit commit-msg; do cp "$CLONE/scripts/git-hooks/$h" "$SEAT/.git/hooks/$h"; chmod +x "$SEAT/.git/hooks/$h"; done
echo e > "$SEAT/e.txt"
git -C "$SEAT" add e.txt
out="$(commit "fix #13")"
rc=$?
if [ $rc -eq 0 ]; then ok "E passed by the seat's own (weakened) copy, which is today's behaviour"; else bad "E rc=$rc: $out"; fi

echo "test-guard-root: $pass passed, $fail failed"
[ $fail -eq 0 ]
