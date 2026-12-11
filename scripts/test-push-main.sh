#!/usr/bin/env bash
# test-push-main.sh — harness for scripts/push-main.sh (2574).
#
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 5, the canonical push wrapper).
#
# Runs real git against a throwaway bare origin, not a stub, so the race and refusal outputs are
# git's own:
#   P1 a clean push lands and exits 0;
#   P2 a pre-push hook refusal whose message says "behind" and "fast-forward" (the words the old
#      matcher took for a race) stops at once: exit 1, the hook's message printed, no "push race"
#      line, the hook run exactly once;
#   P3 a real race (another clone pushed first) is fetched, merged and retried, and lands;
#   P4 a refusal by origin's own hook ("[remote rejected] ... (hook declined)") isn't a race either;
#   P5 GitHub's real "[remote rejected] ... (cannot lock ref" line (Lead, 12-11) is a race, while a
#      hook's message using the same words, or a protected-branch decline, is not.
set -uo pipefail

SCRIPT="$(cd "$(dirname "$0")" && pwd)/push-main.sh"
T="$(mktemp -d "${TMPDIR:-/tmp}/pushmain.XXXXXX")"
trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=t@t
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

git init --bare -q -b main "$T/origin.git"
git clone -q "$T/origin.git" "$T/a" 2>/dev/null
git -C "$T/a" checkout -q -b main 2>/dev/null
echo seed > "$T/a/seed.txt"; git -C "$T/a" add seed.txt; git -C "$T/a" commit -qm seed; git -C "$T/a" push -q origin HEAD:main
git clone -q "$T/origin.git" "$T/b" 2>/dev/null
commit(){ echo "$2" > "$1/$2.txt"; git -C "$1" add "$2.txt"; git -C "$1" commit -qm "$2"; }
pm(){ (cd "$1" && MAX_RETRIES="${2:-4}" bash "$SCRIPT" 2>&1); }

echo "── P1: a clean push lands ──"
commit "$T/a" one
out=$(pm "$T/a"); rc=$?
[ "$rc" = 0 ] && [ "$(git -C "$T/origin.git" rev-parse main)" = "$(git -C "$T/a" rev-parse HEAD)" ] && ok "landed, rc 0" || no "clean push failed (rc $rc): $out"

echo "── P2: a hook refusal stops at once and shows the hook's reason ──"
mkdir -p "$T/hooks"
cat > "$T/hooks/pre-push" <<'HOOK'
#!/usr/bin/env bash
echo run >> "$HOOK_COUNT"
echo "pre-push: REFUSED: test database is behind the tree; not a fast-forward of the schema" >&2
exit 1
HOOK
chmod +x "$T/hooks/pre-push"
git -C "$T/a" config core.hooksPath "$T/hooks"
commit "$T/a" two
export HOOK_COUNT="$T/hook-count"; : > "$HOOK_COUNT"
out=$(pm "$T/a" 5); rc=$?
[ "$rc" = 1 ] && ok "exit 1" || no "exit was $rc"
printf '%s' "$out" | grep -q "REFUSED: test database is behind" && ok "hook's message printed" || no "hook's message missing: $out"
printf '%s' "$out" | grep -q "push race" && no "treated as a race: $out" || ok "no 'push race' line"
[ "$(wc -l < "$HOOK_COUNT" | tr -d ' ')" = 1 ] && ok "hook ran once" || no "hook ran $(wc -l < "$HOOK_COUNT" | tr -d ' ') times"
git -C "$T/a" config --unset core.hooksPath
git -C "$T/a" reset -q --keep HEAD~1

echo "── P3: a real race is merged and retried ──"
git -C "$T/b" pull -q origin main 2>/dev/null
commit "$T/b" other; git -C "$T/b" push -q origin HEAD:main
commit "$T/a" three
out=$(pm "$T/a"); rc=$?
[ "$rc" = 0 ] && ok "landed after the race, rc 0" || no "race not recovered (rc $rc): $out"
printf '%s' "$out" | grep -q "push race (attempt 1/" && ok "said 'push race' once" || no "no race line: $out"
git -C "$T/origin.git" merge-base --is-ancestor "$(git -C "$T/a" rev-parse HEAD~1)" main 2>/dev/null && ok "both sides on origin" || no "origin is missing a side"

echo "── P4: a refusal by origin's hook is not retried ──"
cat > "$T/origin.git/hooks/update" <<'HOOK'
#!/usr/bin/env bash
exit 1
HOOK
chmod +x "$T/origin.git/hooks/update"
commit "$T/a" four
out=$(pm "$T/a" 2); rc=$?
[ "$rc" = 1 ] && printf '%s' "$out" | grep -q "hook declined" && ! printf '%s' "$out" | grep -q "push race" && ok "remote hook refusal not retried" || no "remote refusal mishandled (rc $rc): $out"
rm -f "$T/origin.git/hooks/update"

echo "── P5: GitHub's real lock-race line is a race; a hook's words are not ──"
# The line is copied from Lead's push output, 2026-12-11 10:21 PT (mail 01M9K5N0FT), shas unchanged.
eval "$(sed -n '/^is_race() {/,/^}/p' "$SCRIPT")"
GH=" ! [remote rejected]       HEAD -> main (cannot lock ref 'refs/heads/main': is at bf3448d709d445879332e9a6db39493cc8fbd5f8 but expected f4575f8a3d041d6eabd0c38e2891b846188fcd3e)
error: failed to push some refs to 'https://github.com/mediajunkie/piper-morgan-product.git'"
is_race "$GH" && ok "GitHub's cannot-lock-ref line is a race" || no "GitHub's lock line not taken as a race"
is_race "pre-push: REFUSED: branch is behind; not a fast-forward; cannot lock ref in the test" && no "a hook's words taken as a race" || ok "a hook's words are not a race"
is_race " ! [remote rejected] HEAD -> main (protected branch hook declined)" && no "a protected-branch decline taken as a race" || ok "a protected-branch decline is not a race"

echo "════════ RESULT: $PASS passed, $FAIL failed ════════"
[ "$FAIL" = 0 ]
