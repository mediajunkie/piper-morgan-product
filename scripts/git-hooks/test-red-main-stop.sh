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
grep -q 'outcome=red-main-override red=1 reason="fixes the Tests red" units=1 commits=1 merges=0$' "$log" && ok "R2 one-unit override logs units=1 commits=1 merges=0" || bad "R2 counts: $(grep red-main-override "$log" | tail -1)"
printf '%s' "$out" | grep -q "carries the fix only" && printf '%s' "$out" | grep -q "code $n" && ok "R2 the rule and the pushed commit are printed" || bad "R2 print: $out"

# R13: a passenger (a merged branch) riding the fix is shown and counted on the first-parent line
# (HOST 01MA5T56JV, Arch 01MA5T4877). Measurement only: the push still goes.
git checkout -q -b passenger; code; code; git checkout -q main
git merge -q --no-ff --no-edit passenger; code
out=$(PIPER_RED_MAIN_FIX="fixes the Tests red" git push origin HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && ok "R13 a passenger override still pushes (nothing refuses)" || bad "R13 rc=$rc: $out"
grep -q 'outcome=red-main-override red=1 reason="fixes the Tests red" units=2 commits=4 merges=1$' "$log" && ok "R13 logged units=2 commits=4 merges=1" || bad "R13 counts: $(grep red-main-override "$log" | tail -1)"
printf '%s' "$out" | grep -q "Merge branch 'passenger'" && ! printf '%s' "$out" | grep -qE "^ +[0-9a-f]+ code $((n-2))$" && ok "R13 listed on the first-parent line: the merge, not its branch's commits" || bad "R13 listing: $out"
git branch -q -D passenger

# R14: a range that can't be read (a new main on another remote) logs unknown, never 0.
git init -q --bare "$S/remote2.git"
code
out=$(PIPER_RED_MAIN_FIX="fixes the Tests red" git push "$S/remote2.git" HEAD:main 2>&1); rc=$?
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "commits not measured" && ok "R14 new ref: commits not measured, push goes" || bad "R14 rc=$rc: $out"
grep -q 'units=unknown commits=unknown merges=unknown$' "$log" && ok "R14 logged units=unknown" || bad "R14 log: $(grep red-main-override "$log" | tail -1)"
grep 'red-main-override' "$log" | grep -q 'units=0' && bad "R14 a units=0 was logged" || ok "R14 no units=0 anywhere"
git push -q origin HEAD:main 2>/dev/null || PIPER_RED_MAIN_FIX="test sync" git push -q origin HEAD:main 2>/dev/null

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
# M6 on: GH_GREEN and GH_FAILED list commit shas by conclusion; a sha in neither has no completed run.
# GH_ERROR_ON names one sha whose runs can't be read. With none of the three set, GH_MODE answers every
# call as before. A call that asks for the run id and sha gets "conclusion id sha", as gh's -q prints it.
sha=""; prev=""
for a in "$@"; do [ "$prev" = "--commit" ] && sha="$a"; prev="$a"; done
if [ -n "${GH_GREEN:-}${GH_FAILED:-}${GH_ERROR_ON:-}" ]; then
  [ "$sha" = "${GH_ERROR_ON:-}" ] && { echo "gh: network" >&2; exit 1; }
  concl=""
  case " ${GH_GREEN:-} " in *" $sha "*) concl=success ;; esac
  case " ${GH_FAILED:-} " in *" $sha "*) concl=failure ;; esac
  [ -n "$concl" ] || exit 0
  case "$*" in *databaseId*) echo "$concl 4242 ${GH_SHA_SAYS:-$sha}" ;; *) echo "$concl" ;; esac
  exit 0
fi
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

# M6-M17: the tested ancestor (2651's landing; Arch 01M9PFN720, HOST 01M9PFN6ZK and 01M9PFPQVQ). When the
# pushed tip has no completed run, it passes only as "main plus a tested commit's own changes". Each case
# builds a branch from main with a migration (T), moves main from a second clone, merges main in, and
# pushes the merge (P), which has no run of its own.
git clone -q "$S/remote.git" "$S/other" 2>/dev/null
other() { ( cd "$S/other" && git checkout -q main 2>/dev/null; git pull -q origin main && "$@" && git push -q origin HEAD:main ) >/dev/null 2>&1; }
o_docs()  { k=$(git rev-list --count HEAD); mkdir -p docs; echo "o$k" > "docs/o$k.md"; git add docs; git commit -qm "other docs $k"; }  # runs in a subshell, so it can't count in $n
o_file()  { mkdir -p "$(dirname "$1")"; echo "main's $1 $n" > "$1"; git add "$1"; git commit -qm "other edits $1"; }
fresh()   { git fetch -q origin; git checkout -q -B "case$1" origin/main; }
tested()  { n=$((n+1)); mkdir -p alembic/versions services; echo "rev$n" > "alembic/versions/t$n.py"; echo "code$n" > services/split.py; git add alembic services; git commit -qm "tested $n"; T=$(git rev-parse HEAD); }
merge_main() { git fetch -q origin; git merge -q --no-edit origin/main >/dev/null 2>&1; }
push_as() { out=$(PATH="$S/bin:$PATH" GH_GREEN="${1:-}" GH_FAILED="${2:-}" GH_ERROR_ON="${3:-}" GH_SHA_SAYS="${4:-}" git push origin HEAD:main 2>&1); rc=$?; }
refused() { [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "$2" && ok "$1" || bad "$1 rc=$rc: $out"; }

fresh 6; tested; other o_docs; other o_docs; merge_main
push_as "$T"
[ $rc -eq 0 ] && printf '%s' "$out" | grep -q "migration tested at ${T:0:10}" && ok "M6 tested commit plus main's own commits: pushed" || bad "M6 rc=$rc: $out"
grep -q "outcome=migration-green-ancestor tested=$T run=4242 tip=$(git rev-parse HEAD) merged=3" "$log" && ok "M6 logged the tested commit, the run, the tip and the count" || bad "M6 log: $(grep migration-green-ancestor "$log" | tail -1)"

fresh 7; tested; other o_file services/split.py; git fetch -q origin
git merge -q --no-edit origin/main >/dev/null 2>&1 || { echo "resolved by hand" > services/split.py; git add services/split.py; git commit -qm "merge, resolved"; }
push_as "$T"; refused "M7 main also edited a file the tested commit edited: refused" "by main since"

fresh 8; tested; other o_file alembic/versions/mains_own.py; merge_main
push_as "$T"; refused "M8 main gained a migration after the tested commit: refused" "alembic/ differs"

fresh 9; tested; other o_docs; git fetch -q origin; git merge -q --no-commit --no-ff origin/main >/dev/null 2>&1
echo "slipped in" > services/extra.py; git add services/extra.py; git commit -qm "merge with a hand edit"
push_as "$T"; refused "M9 a hand edit inside the merge commit: refused" "services/extra.py differs from main"

fresh 10; tested; echo "after the run" >> services/split.py; git add services; git commit -qm "one more change"
push_as "$T"; refused "M10 a commit after the tested one changes its file: refused" "is not what the tested commit"

fresh 11; tested; echo "edited" >> "alembic/versions/t$n.py"; git add alembic; git commit -qm "edit the migration"
push_as "$T"; refused "M11 the migration edited after the tested commit: refused" "is not what the tested commit"

fresh 12; tested; other o_file scripts/git-hooks/pre-push; merge_main
push_as "$T"; refused "M12 a hook file changed after the tested commit: refused" "a hook, workflow or custody-check file"

fresh 13; tested; other o_docs; merge_main
push_as "" "$T"; refused "M13 the tested commit's run failed: refused" "isn't a success"
push_as ""; refused "M14 no commit under the tip has a completed run: refused" "isn't a success (none)"
push_as "" "" "$T"; refused "M15 an ancestor's runs unreadable: refused (fails closed)" "couldn't be read"
push_as "$T" "" "" "0000000000000000000000000000000000000000"; refused "M16 a run that names another sha is not this commit's run: refused" "isn't a success"
push_as "$T" "$(git rev-parse HEAD)"; refused "M17 a failed run on the pushed tip itself: refused, the ancestor is not looked for" "isn't a success (failure)"
push_as "$T"
[ $rc -eq 0 ] && ok "M18 the same tip with the tested commit green: pushed" || bad "M18 rc=$rc: $out"

# C1-C4: the custody-trailer check before a push lands (12-18). The seat gets the real checker and
# the lists it reads; a guard commit is one under scripts/git-hooks/.
REPO_ROOT="$(cd "$(dirname "$HOOK")/../.." && pwd)"
if [ -f "$REPO_ROOT/scripts/check_custody_trailer.py" ]; then
  git fetch -q origin; git checkout -q -B custody origin/main
  stub 0 0
  mkdir -p scripts/git-hooks .github/workflows
  cp "$REPO_ROOT/scripts/check_custody_trailer.py" scripts/
  cp "$REPO_ROOT/scripts/git-hooks/guard-files.txt" scripts/git-hooks/
  cp "$REPO_ROOT/.github/workflows/lint.yml" .github/workflows/
  CR="Custody-Read: 01M9M48D9DW2G8QF5G7DA8NAN3"
  guard() { n=$((n+1)); echo "g$n" > "scripts/git-hooks/g$n"; git add "scripts/git-hooks/g$n"; git commit -qm "$1"; }
  guard "guard change, no trailer"
  out=$(git push origin HEAD:main 2>&1); rc=$?
  [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "MISSING $(git rev-parse --short=10 HEAD)" && ok "C1 a guard commit without a trailer: refused, named" || bad "C1 rc=$rc: $out"
  grep -q "outcome=custody-refused" "$log" && ok "C1 logged custody-refused" || bad "C1 log: $(lastlog)"
  git commit -q --amend -m "guard change

$CR"
  if git push -q origin HEAD:main 2>/dev/null; then ok "C2 the same commit with a trailer: pushed"; else bad "C2 refused"; fi
  git checkout -q -b side; guard "branch guard commit, no trailer"; git checkout -q custody
  git merge -q --no-ff -m "merge side

$CR" side
  out=$(git push origin HEAD:main 2>&1); rc=$?
  [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "MISSING" && ok "C3 a merge with the trailer on the merge only: refused (the 12-13 and 12-18 shape)" || bad "C3 rc=$rc: $out"
  git reset -q --keep HEAD~1; git branch -q -D side
  code
  if git push -q origin HEAD:main 2>/dev/null; then ok "C4 a non-guard code push is unaffected"; else bad "C4 refused"; fi
  # C6: a trailer whose id can't resolve: the 12-13 shape, an elided 10-character id. Like CI, the
  # check reads the id's shape; a well-shaped id that names no mail is the commit hook's lookup.
  guard "guard change

Custody-Read: 01M9S60BDX"
  out=$(git push origin HEAD:main 2>&1); rc=$?
  [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "MISSING" && ok "C6 an elided trailer id (12-13's shape): refused" || bad "C6 rc=$rc: $out"
  git reset -q --keep HEAD~1
  # C7: a range that can't be measured says the same words each time and goes on (HOST 01MA5W1EYX).
  git init -q --bare "$S/remote3.git"; guard "guard change to a new main

$CR"
  out=$(git push "$S/remote3.git" HEAD:main 2>&1); rc=$?
  [ $rc -eq 0 ] && printf '%s' "$out" | grep -q "custody not measured" && ok "C7 unmeasurable range: 'custody not measured', push goes" || bad "C7 rc=$rc: $out"
  grep -q "outcome=custody-unmeasured range=" "$log" && ok "C7 logged custody-unmeasured with the range only" || bad "C7 log: $(lastlog)"
  git reset -q --keep HEAD~1
  # C5: hooks loaded from a guard clone (item 10's route), which doesn't hold the pushed commits:
  # the checker must read them from the pushing tree (--repo), or it can't measure and lets it by.
  G="$S/guards"; mkdir -p "$G/scripts/git-hooks" "$G/.github/workflows"
  cp "$HOOK" "$G/scripts/git-hooks/pre-push"; chmod +x "$G/scripts/git-hooks/pre-push"
  cp scripts/check_custody_trailer.py scripts/main-ci-status.sh "$G/scripts/"
  cp scripts/git-hooks/guard-files.txt "$G/scripts/git-hooks/"; cp .github/workflows/lint.yml "$G/.github/workflows/"
  # The public-push gate (2926) has its own test (test-public-push-gate.sh); a stub that passes keeps C5 on custody.
  printf '#!/usr/bin/env bash\ncat >/dev/null\nexit 0\n' > "$G/scripts/run-public-push-gate.sh"
  git config core.hooksPath "$G/scripts/git-hooks"
  guard "guard change from a clone-hooked seat, no trailer"
  out=$(git push origin HEAD:main 2>&1); rc=$?
  [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "MISSING" && ok "C5 hooks from a guard clone: the pushed commit is read and refused" || bad "C5 rc=$rc: $out"
  git reset -q --keep HEAD~1; git config --unset core.hooksPath
else
  bad "C no checker at $REPO_ROOT/scripts/check_custody_trailer.py"
fi

echo "RESULT: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
