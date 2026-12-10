#!/usr/bin/env bash
# test-duty-cycle-heartbeat.sh — harness for scripts/duty-cycle-heartbeat.sh v2.0 (store only, no git).
#
# Rewritten 2026-12-09 (CIO). The old harness tested v1.x: --if-quiet suppression windows, hb(...) commits
# and pushes to origin/main, the last-invoked marker riding the same commit. v2.0 (2026-10-12, R3 step 1)
# removed all of that: the script writes only the non-git store and treats --if-quiet and --no-push as
# no-ops. So 15 of its 16 cases had been failing since 10-12 against behaviour that no longer exists, and no
# CI job or fire ran it (standing-items row 10b3). Those cases are removed here because the behaviour is
# gone, not because they were inconvenient; this harness pins what v2.0 does instead.
#
# Pinned:
#   H1 a fire appends one row (ts, role, fire, source, epoch) to <store>/<today>/<role>.tsv and writes
#      <store>/last-invoked/<role>.txt, and says "recorded";
#   H2 --if-quiet still writes (a quiet fire must still be seen; suppression was the v1 bug class);
#   H3 a second fire appends a second row (one record per invocation, the 10-05 ruling);
#   H4 PIPER_IN_POST_COMMIT_HOOK marks the source as hook;
#   H5 nothing is committed or pushed (origin unchanged, no new local commit);
#   H6 an unwritable store fails loudly with exit 1 (no silent miss: a miss reads as a frozen role);
#   H7 no role is a usage error, exit 2.
set -uo pipefail

SCRIPT="$(cd "$(dirname "$0")" && pwd)/duty-cycle-heartbeat.sh"
T="$(mktemp -d "${TMPDIR:-/tmp}/hbtest.XXXXXX")"
trap 'chmod -R u+w "$T" 2>/dev/null; rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=t@t

git init --bare -q "$T/origin.git"
git clone -q "$T/origin.git" "$T/wt" 2>/dev/null
echo seed > "$T/wt/seed.txt"; git -C "$T/wt" add seed.txt; git -C "$T/wt" commit -qm seed; git -C "$T/wt" push -q origin HEAD:main
STORE="$T/store"; TODAY="$(date +%Y-%m-%d)"
hb(){ (cd "$T/wt" && env -u PIPER_IN_POST_COMMIT_HOOK PIPER_HB_STORE="$STORE" bash "$SCRIPT" "$@"); }

echo "── H1: a fire writes the day's row and the last-invoked marker ──"
out=$(hb testrole start 2>&1); rc=$?
row=$(tail -1 "$STORE/$TODAY/testrole.tsv" 2>/dev/null)
[ "$rc" = 0 ] && printf '%s' "$out" | grep -q "heartbeat-store: testrole start (fire) recorded" && ok "says recorded (rc 0)" || no "no 'recorded' line (rc $rc): $out"
[ "$(printf '%s' "$row" | awk -F'\t' '{print NF}')" = 5 ] && ok "row has 5 columns" || no "row is not 5 columns: $row"
[ "$(printf '%s' "$row" | cut -f2,3,4)" = "$(printf 'testrole\tstart\tfire')" ] && ok "role, fire, source as expected" || no "row fields wrong: $row"
[ -s "$STORE/last-invoked/testrole.txt" ] && cut -f2 "$STORE/last-invoked/testrole.txt" | grep -qx start && ok "last-invoked marker written" || no "last-invoked marker missing or wrong"

echo "── H2: --if-quiet still writes ──"
hb testrole work --if-quiet >/dev/null 2>&1
[ "$(wc -l < "$STORE/$TODAY/testrole.tsv" | tr -d ' ')" = 2 ] && ok "quiet fire recorded (2 rows)" || no "quiet fire not recorded"

echo "── H3: one record per invocation ──"
hb testrole work >/dev/null 2>&1
[ "$(wc -l < "$STORE/$TODAY/testrole.tsv" | tr -d ' ')" = 3 ] && ok "third fire appended (3 rows)" || no "rows not appended"
cut -f2 "$STORE/last-invoked/testrole.txt" | grep -qx work && ok "marker holds the latest fire" || no "marker not updated"

echo "── H4: the post-commit hook marks its source ──"
(cd "$T/wt" && PIPER_IN_POST_COMMIT_HOOK=1 PIPER_HB_STORE="$STORE" bash "$SCRIPT" testrole work >/dev/null 2>&1)
[ "$(tail -1 "$STORE/$TODAY/testrole.tsv" | cut -f4)" = hook ] && ok "source = hook" || no "source not hook"

echo "── H5: no git writes ──"
[ "$(git -C "$T/wt" rev-list --count HEAD)" = 1 ] && ok "no local commit" || no "a local commit was made"
[ "$(git -C "$T/origin.git" rev-list --count main)" = 1 ] && ok "origin unchanged" || no "origin moved"

echo "── H6: an unwritable store fails loudly ──"
mkdir -p "$T/ro"; chmod 555 "$T/ro"
out=$(cd "$T/wt" && PIPER_HB_STORE="$T/ro/store" bash "$SCRIPT" testrole work 2>&1); rc=$?
[ "$rc" = 1 ] && printf '%s' "$out" | grep -q "FAILED to write" && ok "exit 1 with FAILED line" || no "unwritable store not loud (rc $rc): $out"

echo "── H7: no role is a usage error ──"
(cd "$T/wt" && PIPER_HB_STORE="$STORE" bash "$SCRIPT" >/dev/null 2>&1); rc=$?
[ "$rc" = 2 ] && ok "usage exit 2" || no "usage exit was $rc"

echo "════════ RESULT: $PASS passed, $FAIL failed ════════"
[ "$FAIL" = 0 ]
