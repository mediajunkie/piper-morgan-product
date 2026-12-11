#!/usr/bin/env bash
# Synthetic end-to-end test of the red-main stop (2603) and the migration check (2624) in
# scripts/git-hooks/pre-push.
# Usage: scripts/git-hooks/test-red-main-stop.sh [scripts/git-hooks/pre-push]
# Builds a bare remote and a seat clone with the hook, and puts a stub at the clone's
# scripts/main-ci-status.sh (the hook takes no status command from the environment), so no network
# call is made. The synthetic repo has no gates script and
# no pytest env, so the hook's gates and smoke fail open there; only the red-main stop is under test.
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 5, pushing to main)
set -u
HOOK="$(cd "$(dirname "${1:-$0}")" && pwd)/pre-push"
[ -n "${1:-}" ] && HOOK="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
S="$(mktemp -d "${TMPDIR:-/tmp}/redmain.XXXXXX")"
trap 'rm -rf "$S"' EXIT
cd "$S" || exit 2
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
unset PIPER_RED_MAIN_FIX PIPER_RED_MAIN_TTL
pass=0; fail=0
ok()  { echo "PASS $1"; pass=$((pass+1)); }
bad() { echo "FAIL $1"; fail=$((fail+1)); }

git init -q --bare remote.git
git clone -q remote.git seat 2>/dev/null
cd seat
git checkout -q -b main 2>/dev/null
echo a > README; git add README; git commit -qm A; git push -q origin HEAD:main
cp "$HOOK" .git/hooks/pre-push; chmod +x .git/hooks/pre-push
common=$(git rev-parse --git-common-dir)
log="$common/piper-prepush-smoke.log"
calls="$S/calls"; : > "$calls"

stub() { # stub <red> <stalled> [measured=yes]
  cat > "$S/status" <<EOF
#!/usr/bin/env bash
echo call >> "$calls"
[ "${3:-yes}" = yes ] || { echo "gh: network down" >&2; exit 3; }
echo "Tests                          FAILURE 2026-12-11T18:00:00Z (0h ago)"
echo "Code Quality                   SUCCESS 2026-12-11T18:00:00Z (0h ago)"
echo "main-ci-status: 2 workflows: \$((2-$1)) green, $1 red, 0 unmeasured, $2 stalled; coverage ok"
[ "$1" -gt 0 ] || [ "$2" -gt 0 ] && exit 1
exit 0
EOF
  chmod +x "$S/status"
  mkdir -p scripts; cp "$S/status" scripts/main-ci-status.sh
  rm -f "$common/piper-main-ci-cache"
}
n=0
code() { n=$((n+1)); mkdir -p services; echo "x$n" > "services/m$n.py"; git add services; git commit -qm "code $n"; }
docs() { n=$((n+1)); mkdir -p docs; echo "x$n" > "docs/d$n.md"; git add docs; git commit -qm "docs $n"; }
lastlog() { tail -1 "$log" 2>/dev/null; }

stub 1 0
code
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "REFUSED. Main is red: Tests"; then ok "R1 red main: code push refused, names the red workflow"; else bad "R1 rc=$rc: $out"; fi
lastlog | grep -q "outcome=red-main-refused red=1" && ok "R1 logged red-main-refused" || bad "R1 log: $(lastlog)"

out=$(PIPER_RED_MAIN_FIX="fixes the Tests red" git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && printf '%s' "$out" | grep -q "pushing as its fix"; then ok "R2 the fix: override pushes"; else bad "R2 rc=$rc: $out"; fi
grep -q 'outcome=red-main-override red=1 reason="fixes the Tests red"' "$log" && ok "R2 override logged with its reason" || bad "R2 log: $(lastlog)"

docs
if git push -q origin HEAD:main 2>/dev/null; then ok "R3 red main: a docs-only push goes"; else bad "R3 docs push refused"; fi

code
if git push -q origin HEAD:refs/heads/side 2>/dev/null; then ok "R4 red main: a code push to a branch goes"; else bad "R4 branch push refused"; fi
git reset -q --keep HEAD~1

stub 0 0
code
: > "$calls"
if git push -q origin HEAD:main 2>/dev/null; then ok "R5 green main: code push goes"; else bad "R5 refused"; fi
[ -s "$common/piper-main-ci-cache" ] && ok "R5 verdict cached" || bad "R5 no cache"

stub 1 0; printf '%s\t0\t\n' "$(date +%s)" > "$common/piper-main-ci-cache"; : > "$calls"
code
if git push -q origin HEAD:main 2>/dev/null && [ ! -s "$calls" ]; then ok "R6 a fresh cached green is used, no status call"; else bad "R6 cache not used (calls=$(wc -l < "$calls"))"; fi
code
out=$(PIPER_RED_MAIN_TTL=0 git push origin HEAD:main 2>&1); rc=$?
if [ $rc -ne 0 ] && [ -s "$calls" ]; then ok "R6 an expired cache re-reads and refuses"; else bad "R6 expired cache rc=$rc"; fi
git reset -q --keep HEAD~1

stub 0 0 no
code
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && printf '%s' "$out" | grep -q "could not be read"; then ok "R7 status unreadable: push goes, loudly"; else bad "R7 rc=$rc: $out"; fi
grep -q "outcome=red-main-unmeasured" "$log" && ok "R7 logged red-main-unmeasured" || bad "R7 log: $(lastlog)"
[ ! -f "$common/piper-main-ci-cache" ] && ok "R7 an unmeasured read is not cached" || bad "R7 cached an unmeasured read"

stub 0 1
code
base=$(git rev-parse origin/main); tip=$(git rev-parse HEAD)
if git push -q origin HEAD:main 2>/dev/null; then ok "R8 a stall alone doesn't refuse"; else bad "R8 refused on a stall"; fi

grep -q "outcome=push-seen range=$base..$tip" "$log" && ok "R9 the push's range is recorded (push-seen)" || bad "R9 no push-seen line for $base..$tip"
docs; git push -q origin HEAD:main 2>/dev/null
grep -q "range=$tip..$(git rev-parse HEAD)" "$log" && bad "R9 a docs push was recorded" || ok "R9 a docs push is not recorded"

# R10: the counter (scripts/no-verify-count.py) finds a code commit pushed with --no-verify, and only it.
COUNTER="$(cd "$(dirname "$HOOK")/.." && pwd)/no-verify-count.py"
if [ -f "$COUNTER" ]; then
  stub 0 0
  code; git push -q origin HEAD:main 2>/dev/null
  code; nv=$(git rev-parse --short=10 HEAD); git push -q --no-verify origin HEAD:main 2>/dev/null
  out=$(python3 "$COUNTER" --days 1 --hook "$HOOK")
  printf '%s\n' "$out" | grep -q "UNSEEN $nv" && ok "R10 the --no-verify commit is counted" || bad "R10 not counted: $out"
  [ "$(printf '%s\n' "$out" | grep -c UNSEEN)" = 1 ] && ok "R10 only that one" || bad "R10 count: $out"
  printf '%s\n' "$out" | grep -q 'OVERRIDE .* reason=fixes the Tests red' && ok "R10 overrides listed with their reasons" || bad "R10 no override listed: $out"
  printf '%s\n' "$out" | grep -qE 'red-main stop: [1-9][0-9]* overrides, [1-9][0-9]* unmeasured' && ok "R10 override and unmeasured counts" || bad "R10 counts: $out"
else
  bad "R10 no counter beside the hook ($COUNTER)"
fi

# R11: the environment can't swap the status command or pin a stale green (Arch 01M9K6NWP3).
stub 1 0
code
out=$(PIPER_MAIN_CI_STATUS_CMD=/usr/bin/true git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && printf '%s' "$out" | grep -q REFUSED && ok "R11 PIPER_MAIN_CI_STATUS_CMD is ignored" || bad "R11 env command honoured (rc=$rc)"
printf '%s\t0\t\n' "$(( $(date +%s) - 1000 ))" > "$common/piper-main-ci-cache"
out=$(PIPER_RED_MAIN_TTL=999999 git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && ok "R11 a TTL over 900 is capped: a 1000 s old green is re-read" || bad "R11 stale green pinned by a huge TTL"
git reset -q --keep HEAD~1

# R12: a line break in the override reason can't forge a second record (HOST 01M9K6WB1W).
stub 1 0
code
before=$(wc -l < "$log" | tr -d ' ')
PIPER_RED_MAIN_FIX="$(printf 'real fix\nts=x outcome=push-seen range=%040d..%040d' 0 0)" git push -q origin HEAD:main 2>/dev/null
forged=$(grep -c "^ts=x outcome=push-seen" "$log")
[ "$forged" = 0 ] && ok "R12 no forged push-seen record" || bad "R12 forged record written"
grep -q 'outcome=red-main-override red=1 reason="real fixts=x outcome=push-seen' "$log" && ok "R12 the reason is kept on its one line" || bad "R12 reason line: $(grep red-main-override "$log" | tail -1)"

# M1-M5: a migration lands only on a green Tests run for its tip, failing closed (2624). A stub `gh`
# first on PATH answers `gh run list`: GH_MODE=success|failure|none|error.
mkdir -p "$S/bin"
cat > "$S/bin/gh" <<'GH'
#!/usr/bin/env bash
echo "$*" >> "$GH_CALLS"
case "$*" in *"--status completed --limit 1"*) ;; *) echo "not asked for the newest completed run: $*" >&2; exit 9 ;; esac
case "${GH_MODE:-none}" in
  success) echo success ;;
  failure) echo failure ;;
  none) ;;
  error) echo "gh: network" >&2; exit 1 ;;
esac
GH
chmod +x "$S/bin/gh"
export GH_CALLS="$S/gh-calls"
stub 0 0
mig(){ n=$((n+1)); mkdir -p alembic/versions; echo "rev$n" > "alembic/versions/r$n.py"; git add alembic; git commit -qm "migration $n"; }
mig
: > "$GH_CALLS"
out=$(PATH="$S/bin:$PATH" GH_MODE=failure git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && printf '%s' "$out" | grep -q "isn't a success (failure)" && ok "M1 newest completed run failed: refused" || bad "M1 rc=$rc: $out"
grep -q -- "--commit $(git rev-parse HEAD)" "$GH_CALLS" && ok "M1 asked about the pushed tip" || bad "M1 gh not asked about the tip: $(cat "$GH_CALLS")"
out=$(PATH="$S/bin:$PATH" GH_MODE=none git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && ok "M2 migration with no run: refused" || bad "M2 rc=$rc"
out=$(PATH="$S/bin:$PATH" GH_MODE=error git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && printf '%s' "$out" | grep -q "couldn't be read" && ok "M3 runs unreadable: refused (fails closed)" || bad "M3 rc=$rc: $out"
grep -q "outcome=migration-unreadable-refused" "$log" && ok "M3 logged" || bad "M3 not logged"
if PATH="$S/bin:$PATH" GH_MODE=success git push -q origin HEAD:main 2>/dev/null; then ok "M4 migration with a green run: pushed"; else bad "M4 refused"; fi
grep -q "outcome=migration-green" "$log" && ok "M4 logged migration-green" || bad "M4 not logged"
code; : > "$GH_CALLS"
if PATH="$S/bin:$PATH" GH_MODE=error git push -q origin HEAD:main 2>/dev/null && [ ! -s "$GH_CALLS" ]; then ok "M5 a non-migration push doesn't ask gh"; else bad "M5 non-migration push affected"; fi

echo "RESULT: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
