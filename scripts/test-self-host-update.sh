#!/usr/bin/env bash
# test-self-host-update.sh — harness for scripts/self_host_update.sh (issue 2532).
#
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 18, the self-host release
# channel); issue 2532, Arch's ruling of 2026-12-12 (issue comment 7662004701). The guide's
# "Update later" section (docs/installation/self-host-guide.md) is rewritten around it by Docs.
#
# Real git against a throwaway origin with three release tags: v0.9.0.0, v0.9.1.0 (no database
# change) and v0.9.2.0 (changes alembic/). The interpreter is a stub that records its arguments,
# so no package is installed and no database is touched.
#   U1 a plain update lands: tag checked out, pip then alembic called, from and to printed;
#   U2 local changes to a tracked file: refused, nothing moved, nothing called;
#   U3 already on the newest release: exit 0, nothing called;
#   U4 a release that changes alembic/: with no terminal and no flag it stops with the backup
#      line and moves nothing; with --i-have-a-backup it lands;
#   U5 forward only: a copy ahead of the newest release, and a copy on another branch, are refused;
#   U6 --check says what would happen and changes nothing;
#   U7 a failed install exits 2 and says which commands to run;
#   U8 an untracked .env is not a local change and is left byte-for-byte alone.
set -uo pipefail

SCRIPT="$(cd "$(dirname "$0")" && pwd)/self_host_update.sh"
T="$(mktemp -d "${TMPDIR:-/tmp}/selfhost.XXXXXX")"
trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=t@t
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

# The stub interpreter: records each call; fails pip when FAIL_PIP is set.
cat > "$T/py" <<'STUB'
#!/usr/bin/env bash
echo "$*" >> "$PY_LOG"
case "$*" in *"pip install"*) [ -n "${FAIL_PIP:-}" ] && exit 1 ;; esac
exit 0
STUB
chmod +x "$T/py"
export SELF_HOST_UPDATE_PYTHON="$T/py"

# Origin: three releases on main, then one commit after the last release.
git init -q -b main "$T/src"
(
  cd "$T/src"
  mkdir -p alembic/versions scripts
  cp "$SCRIPT" scripts/self_host_update.sh
  echo "one" > app.txt; echo "r" > requirements.txt; echo "m1" > alembic/versions/001.py
  git add -A; git commit -q -m "release 0"; git tag -a v0.9.0.0 -m "v0.9.0.0"
  echo "two" > app.txt; git commit -q -am "release 1"; git tag -a v0.9.1.0 -m "v0.9.1.0"
  echo "m2" > alembic/versions/002.py; git add -A; git commit -q -m "release 2"; git tag -a v0.9.2.0 -m "v0.9.2.0"
  echo "three" > app.txt; git commit -q -am "after the last release"
  git branch side v0.9.0.0; git checkout -q side; echo "side" > side.txt; git add -A; git commit -q -m "side work"; git checkout -q main
)

# A fresh copy on a given tag, seeing only the tags up to $2 (later ones deleted from its origin).
copy(){ # copy NAME AT_TAG NEWEST_VISIBLE
  rm -rf "$T/origin-$1" "$T/$1"
  git clone -q --bare "$T/src" "$T/origin-$1"
  case "$3" in
    v0.9.0.0) git -C "$T/origin-$1" tag -d v0.9.1.0 v0.9.2.0 >/dev/null ;;
    v0.9.1.0) git -C "$T/origin-$1" tag -d v0.9.2.0 >/dev/null ;;
  esac
  git clone -q "$T/origin-$1" "$T/$1"
  git -C "$T/$1" checkout -q "$2"
  export PY_LOG="$T/$1.pylog"; : > "$PY_LOG"
}
at(){ git -C "$T/$1" describe --tags --exact-match HEAD 2>/dev/null || git -C "$T/$1" rev-parse --short HEAD; }
run(){ (cd "$T/$1" && shift && "$SCRIPT" "$@" </dev/null) > "$T/out" 2>&1; echo $?; }

echo "U1 a plain update"
copy u1 v0.9.0.0 v0.9.1.0
rc=$(run u1)
[ "$rc" = 0 ] && ok "exit 0" || no "exit $rc: $(cat "$T/out")"
[ "$(at u1)" = v0.9.1.0 ] && ok "the copy is on v0.9.1.0" || no "the copy is on $(at u1)"
[ "$(sed -n 1p "$PY_LOG")" = "-m pip install --quiet -r requirements.txt" ] && [ "$(sed -n 2p "$PY_LOG")" = "-m alembic upgrade head" ] && [ "$(wc -l < "$PY_LOG" | tr -d ' ')" = 2 ] \
  && ok "pip, then alembic, and nothing else" || no "calls were: $(cat "$PY_LOG")"
grep -q "Updated: v0.9.0.0 -> v0.9.1.0." "$T/out" && grep -q "releases/tag/v0.9.1.0" "$T/out" && ok "from, to and the notes link printed" || no "output: $(cat "$T/out")"
grep -q "pg_dump" "$T/out" && no "a backup was asked for with no database change" || ok "no backup question when alembic/ did not change"

echo "U2 local changes"
copy u2 v0.9.0.0 v0.9.1.0
echo "mine" >> "$T/u2/app.txt"
rc=$(run u2)
[ "$rc" = 1 ] && ok "exit 1" || no "exit $rc"
[ "$(at u2)" = v0.9.0.0 ] && [ ! -s "$PY_LOG" ] && ok "nothing moved, nothing called" || no "moved to $(at u2) or called: $(cat "$PY_LOG")"
grep -q "local changes" "$T/out" && grep -q "app.txt" "$T/out" && grep -q "Nothing was changed" "$T/out" && ok "names the file and says nothing was changed" || no "output: $(cat "$T/out")"

echo "U3 already newest"
copy u3 v0.9.1.0 v0.9.1.0
rc=$(run u3)
[ "$rc" = 0 ] && [ ! -s "$PY_LOG" ] && grep -q "already on v0.9.1.0" "$T/out" && ok "exit 0, says so, nothing called" || no "rc=$rc out=$(cat "$T/out")"

echo "U4 a release that changes the database"
copy u4 v0.9.1.0 v0.9.2.0
rc=$(run u4)
[ "$rc" = 1 ] && [ "$(at u4)" = v0.9.1.0 ] && [ ! -s "$PY_LOG" ] && ok "no terminal, no flag: stopped, nothing moved or called" || no "rc=$rc at=$(at u4) calls=$(cat "$PY_LOG")"
grep -q "docker compose exec -T postgres pg_dump -U piper piper_morgan > piper-backup-before-v0.9.2.0.sql" "$T/out" && ok "the exact backup line is printed" || no "output: $(cat "$T/out")"
rc=$(run u4 --i-have-a-backup)
[ "$rc" = 0 ] && [ "$(at u4)" = v0.9.2.0 ] && [ "$(wc -l < "$PY_LOG" | tr -d ' ')" = 2 ] && ok "with --i-have-a-backup it lands" || no "rc=$rc at=$(at u4) out=$(cat "$T/out")"
copy u4b v0.9.0.0 v0.9.2.0
rc=$(run u4b)
[ "$rc" = 1 ] && [ "$(at u4b)" = v0.9.0.0 ] && ok "two releases behind with a database change in between: also stopped" || no "rc=$rc at=$(at u4b)"

echo "U5 forward only"
copy u5 v0.9.2.0 v0.9.2.0
git -C "$T/u5" checkout -q origin/main
before="$(git -C "$T/u5" rev-parse HEAD)"
rc=$(run u5 --i-have-a-backup)
[ "$rc" = 1 ] && [ "$(git -C "$T/u5" rev-parse HEAD)" = "$before" ] && [ ! -s "$PY_LOG" ] && grep -q "only moves forward" "$T/out" && ok "a copy ahead of the newest release is refused" || no "rc=$rc out=$(cat "$T/out")"
copy u5b v0.9.0.0 v0.9.2.0
git -C "$T/u5b" checkout -q origin/side
before="$(git -C "$T/u5b" rev-parse HEAD)"
rc=$(run u5b --i-have-a-backup)
[ "$rc" = 1 ] && [ "$(git -C "$T/u5b" rev-parse HEAD)" = "$before" ] && [ ! -s "$PY_LOG" ] && ok "a copy on another branch is refused" || no "rc=$rc out=$(cat "$T/out")"

echo "U6 --check"
copy u6 v0.9.0.0 v0.9.2.0
rc=$(run u6 --check)
[ "$rc" = 0 ] && [ "$(at u6)" = v0.9.0.0 ] && [ ! -s "$PY_LOG" ] && grep -q "v0.9.0.0 -> v0.9.2.0" "$T/out" && grep -q "changes the database" "$T/out" && ok "says what would happen, changes nothing" || no "rc=$rc out=$(cat "$T/out")"

echo "U7 a failed install"
copy u7 v0.9.0.0 v0.9.1.0
rc=$( (cd "$T/u7" && FAIL_PIP=1 "$SCRIPT" </dev/null) > "$T/out" 2>&1; echo $? )
[ "$rc" = 2 ] && grep -q "installing its requirements failed" "$T/out" && ! grep -q "alembic upgrade head$" "$PY_LOG" && ok "exit 2, says so, the database step did not run" || no "rc=$rc out=$(cat "$T/out") calls=$(cat "$PY_LOG")"

echo "U8 an untracked .env"
copy u8 v0.9.0.0 v0.9.1.0
printf 'SECRET=keep-me\n' > "$T/u8/.env"
sum_before="$(cksum < "$T/u8/.env")"
rc=$(run u8)
[ "$rc" = 0 ] && [ "$(at u8)" = v0.9.1.0 ] && [ "$(cksum < "$T/u8/.env")" = "$sum_before" ] && ok "updated, and .env is byte-for-byte the same" || no "rc=$rc out=$(cat "$T/out")"
grep -q "keep-me" "$T/out" && no ".env's contents were printed" || ok ".env's contents were not printed"

echo
echo "self_host_update: $PASS passed, $FAIL failed"
[ "$FAIL" = 0 ]
