#!/usr/bin/env bash
# Synthetic end-to-end test of the code-push hold in scripts/git-hooks/pre-push (CIO 01MANP3C34;
# HOST 01MANP5GR8, Arch 01MANPF56C). Usage: scripts/git-hooks/test-code-push-hold.sh [pre-push]
# A bare remote and a seat clone with the hook; scripts/main-ci-status.sh is a stub (green unless a
# case makes it red), so no network call is made. Gates and smoke fail open in the synthetic repo.
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 5, the code-push hold)
set -u
HOOK="$(cd "$(dirname "${1:-$0}")" && pwd)/pre-push"
[ -n "${1:-}" ] && HOOK="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
S="$(mktemp -d "${TMPDIR:-/tmp}/codehold.XXXXXX")"
trap 'rm -rf "$S"' EXIT
cd "$S" || exit 2
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
unset PIPER_RED_MAIN_FIX PIPER_RED_MAIN_TTL PIPER_CODE_HOLD_OVERRIDE
pass=0; fail=0
ok()  { echo "PASS $1"; pass=$((pass+1)); }
bad() { echo "FAIL $1"; fail=$((fail+1)); }

git init -q --bare -b main remote.git
git clone -q remote.git seat 2>/dev/null
cd seat
git checkout -q -b main 2>/dev/null
echo a > README; git add README; git commit -qm A; git push -q origin HEAD:main
cp "$HOOK" .git/hooks/pre-push; chmod +x .git/hooks/pre-push
common=$(git rev-parse --git-common-dir)
log="$common/piper-prepush-smoke.log"
stub() { # stub <red>
  mkdir -p scripts
  cat > scripts/main-ci-status.sh <<EOS
#!/usr/bin/env bash
echo "Tests                          $([ "$1" -gt 0 ] && echo FAILURE || echo SUCCESS) 2026-12-24T18:00:00Z (0h ago)"
echo "main-ci-status: 1 workflows: \$((1-$1)) green, $1 red, 0 unmeasured, 0 stalled; coverage ok"
EOS
  chmod +x scripts/main-ci-status.sh
  rm -f "$common/piper-main-ci-cache"
}
n=0
code() { n=$((n+1)); mkdir -p services; echo "x$n" > "services/m$n.py"; git add services; git commit -qm "code $n"; }
docs() { n=$((n+1)); mkdir -p docs; echo "x$n" > "docs/d$n.md"; git add docs; git commit -qm "docs $n"; }
hold() { # hold <file text>: put the hold on origin/main (a docs push)
  mkdir -p ops; printf '%s' "$1" > ops/code-push-hold.md; git add ops; git commit -qm "hold"
  git push -q origin HEAD:main 2>/dev/null || { echo "setup: hold push failed"; exit 2; }
}
unhold() { git rm -q ops/code-push-hold.md; git commit -qm unhold; git push -q origin HEAD:main 2>/dev/null; }
lastlog() { tail -1 "$log" 2>/dev/null; }

stub 0
git add scripts; git commit -qm stub; git push -q origin HEAD:main 2>/dev/null

code
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "H1 no hold: a code push goes" || bad "H1 rc=$rc: $out"

hold $'note: line one is never printed\nwho: lead\nwhy: promotion gating Tests on abc\nuntil: the promotion is served\n'
code
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "REFUSED. A code-push hold is on main"; then ok "H2 hold: a code push is refused"; else bad "H2 rc=$rc: $out"; fi
printf '%s' "$out" | grep -q "who: lead" && printf '%s' "$out" | grep -q "why: promotion gating" && printf '%s' "$out" | grep -q "until: the promotion is served" && ok "H2 prints who, why, until" || bad "H2 fields: $out"
printf '%s' "$out" | grep -q "line one" && bad "H2 printed more than the three fields" || ok "H2 prints nothing else from the file"
grep -q "outcome=code-push-held seat=main" "$log" && ok "H2 logged code-push-held with the seat" || bad "H2 log: $(lastlog)"

git reset -q --hard HEAD~1
docs
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "H3 hold: a docs push goes" || bad "H3 rc=$rc: $out"

n=$((n+1)); mkdir -p scripts; echo "x$n" > "scripts/tool$n.sh"; git add scripts; git commit -qm "tool $n"
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "H3b hold: a scripts/ push (gates paths, not code paths) goes" || bad "H3b rc=$rc: $out"

code
git push -q origin HEAD:refs/heads/side 2>/dev/null; rc=$?
[ $rc -eq 0 ] && ok "H4 hold: a branch push goes" || bad "H4 rc=$rc"

out=$(PIPER_CODE_HOLD_OVERRIDE="fix for the login page" git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "overriding it: fix for the login page" && ok "H5 override pushes" || bad "H5 rc=$rc: $out"
grep -q 'outcome=code-push-hold-override seat=main reason="fix for the login page"' "$log" && ok "H5 override logged with seat and reason" || bad "H5 log: $(lastlog)"

stub 1; git add scripts; git commit -qm red; code
out=$(PIPER_RED_MAIN_FIX="fixes Tests" git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "passing as a red-main fix" && ok "H6 a red-main fix passes the hold" || bad "H6 rc=$rc: $out"
grep -q "outcome=code-push-hold-red-fix seat=main" "$log" && ok "H6 logged" || bad "H6 log: $(lastlog)"
stub 0; git add scripts; git commit -qm green; PIPER_RED_MAIN_FIX=x git push -q origin HEAD:main 2>/dev/null

unhold
hold $'please nobody push code\nthanks\nthird line\nfourth line\n'
code
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && printf '%s' "$out" | grep -q "please nobody push code" && printf '%s' "$out" | grep -q "third line" && ! printf '%s' "$out" | grep -q "fourth line" && ok "H7 a malformed hold still holds, prints its first three lines" || bad "H7 rc=$rc: $out"
git reset -q --hard HEAD~1

hold $''
code
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -ne 0 ] && ok "H8 an empty hold file still holds" || bad "H8 rc=$rc: $out"
git reset -q --hard HEAD~1

unhold
code
out=$(git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "H9 hold removed: a code push goes" || bad "H9 rc=$rc: $out"

git init -q --bare -b main "$S/fresh.git"
out=$(git push "$S/fresh.git" HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "H10 a new remote main (no tip to read): goes" || bad "H10 rc=$rc: $out"

echo "RESULT: $pass passed, $fail failed"
[ $fail -eq 0 ]
