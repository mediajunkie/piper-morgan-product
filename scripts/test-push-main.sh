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
#   P7 (2673) a merge that fails without a conflict (a local change the merge would overwrite)
#      says "not a conflict" and shows git's message; a real conflict names its file.
#   P8 (12-13) a guard commit without Custody-Read, alone or under a merge that carries one, exits 2
#      and pushes nothing; with the trailer, or squashed with it, it lands; no checker, no check.
#   P6 (2645) --suite-result: a green result for a commit in the pushed history lands; a result
#      with a failure, one from another history, one from a dirty tree, one with no stamp and a
#      missing file each exit 2 and push nothing.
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

echo "── P7: a failed merge is called a conflict only when it is one (2673) ──"
git -C "$T/b" pull -q origin main 2>/dev/null
echo b-side > "$T/b/p7.txt"; git -C "$T/b" add p7.txt; git -C "$T/b" commit -qm p7b; git -C "$T/b" push -q origin HEAD:main
commit "$T/a" p7a
echo local-edit > "$T/a/p7.txt"
out=$(pm "$T/a"); rc=$?
[ "$rc" = 1 ] && printf '%s' "$out" | grep -q "merge failed, not a conflict" && printf '%s' "$out" | grep -qi "untracked working tree files would be overwritten\|would be overwritten" && ! printf '%s' "$out" | grep -q "merge conflict" && ok "non-conflict merge failure named as such, git's message shown" || no "P7a (rc $rc): $out"
rm -f "$T/a/p7.txt"
git -C "$T/a" merge -q --no-edit origin/main 2>/dev/null
git -C "$T/b" pull -q origin main 2>/dev/null
echo b2 > "$T/b/p7.txt"; git -C "$T/b" commit -qam p7b2; git -C "$T/b" push -q origin HEAD:main
echo a2 > "$T/a/p7.txt"; git -C "$T/a" commit -qam p7a2
out=$(pm "$T/a"); rc=$?
[ "$rc" = 1 ] && printf '%s' "$out" | grep -q "merge conflict in: p7.txt" && ok "a real conflict names its file" || no "P7b (rc $rc): $out"
git -C "$T/a" merge --abort 2>/dev/null; git -C "$T/a" reset -q --keep origin/main 2>/dev/null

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

echo "── P6: --suite-result ties the landing to a full-suite run (2645) ──"
psr(){ (cd "$1" && bash "$SCRIPT" --suite-result "$2" 2>&1); }
tip(){ git -C "$T/origin.git" rev-parse main; }
git -C "$T/a" pull -q origin main 2>/dev/null
commit "$T/a" five
RAN=$(git -C "$T/a" rev-parse HEAD)
GREEN="....\n25715 passed, 364 skipped, 395 deselected, 3 xfailed in 1043.95s (0:17:23)"
RED="..F.\nFAILED tests/unit/test_x.py::test_new_failure\n1 failed, 25714 passed, 364 skipped in 1043.95s (0:17:23)"
before=$(tip)
printf "run-sweep full: commit=$RAN dirty=0\n$RED\n" > "$T/red.txt"
out=$(psr "$T/a" "$T/red.txt"); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && printf '%s' "$out" | grep -q "test_new_failure" && ok "a result with a new failure: exit 2, nothing pushed, the failure named" || no "red result not refused (rc $rc): $out"
printf "run-sweep full: commit=$RAN dirty=2\n$GREEN\n" > "$T/dirty.txt"
out=$(psr "$T/a" "$T/dirty.txt"); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && printf '%s' "$out" | grep -q "uncommitted" && ok "a result from a dirty tree: exit 2, nothing pushed" || no "dirty result not refused (rc $rc): $out"
printf "run-sweep full: commit=%040d dirty=0\n$GREEN\n" 7 > "$T/other.txt"
out=$(psr "$T/a" "$T/other.txt"); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && printf '%s' "$out" | grep -q "not in the history being pushed" && ok "a result from another history: exit 2, nothing pushed" || no "foreign result not refused (rc $rc): $out"
printf "$GREEN\n" > "$T/nostamp.txt"
out=$(psr "$T/a" "$T/nostamp.txt"); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && ok "a result with no stamp line: exit 2, nothing pushed" || no "unstamped result not refused (rc $rc): $out"
out=$(psr "$T/a" "$T/absent.txt"); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && ok "a missing file: exit 2, nothing pushed" || no "missing file not refused (rc $rc): $out"
out=$( (cd "$T/a" && bash "$SCRIPT" --suite-result 2>&1) ); rc=$?
[ "$rc" = 2 ] && [ "$(tip)" = "$before" ] && ok "the option with no file: exit 2, nothing pushed" || no "bare option not refused (rc $rc): $out"
printf "run-sweep full: commit=$RAN dirty=0\n$GREEN\n" > "$T/green.txt"
commit "$T/a" six
out=$(psr "$T/a" "$T/green.txt"); rc=$?
[ "$rc" = 0 ] && [ "$(tip)" = "$(git -C "$T/a" rev-parse HEAD)" ] && printf '%s' "$out" | grep -q "suite result accepted (ran on ${RAN:0:10}, judge passed; 1 commit(s) since the run)" && ok "a green result for a commit in the pushed history lands, and says 1 commit since the run" || no "green result did not land (rc $rc): $out"

echo "── P8: guard commits need Custody-Read in every non-merge commit (12-13) ──"
SRC="$(cd "$(dirname "$SCRIPT")/.." && pwd)"
C="$T/c"; git clone -q "$T/origin.git" "$C" 2>/dev/null
mkdir -p "$C/scripts/git-hooks" "$C/.github/workflows"
cp "$SRC/scripts/check_custody_trailer.py" "$C/scripts/"
printf '# none\n' > "$C/scripts/git-hooks/guard-files.txt"
printf 'jobs:\n' > "$C/.github/workflows/lint.yml"
git -C "$C" add scripts .github
git -C "$C" commit -qm "seed the checker" -m "Custody-Read: 01M9S273K5AA569F4SXY4PHVH7"
git -C "$C" push -q origin HEAD:main
ctip(){ git -C "$C" ls-remote origin refs/heads/main | cut -f1; }
echo x > "$C/scripts/git-hooks/hook-a"; git -C "$C" add scripts/git-hooks/hook-a; git -C "$C" commit -qm "guard, no trailer"
before=$(ctip); out=$(pm "$C"); rc=$?
[ "$rc" = 2 ] && [ "$(ctip)" = "$before" ] && printf '%s' "$out" | grep -q "MISSING" && ok "P8a a guard commit without a trailer: exit 2, nothing pushed, the commit named" || no "P8a not refused (rc $rc): $out"
git -C "$C" commit -q --amend -m "guard, with trailer" -m "Custody-Read: 01M9S273K5AA569F4SXY4PHVH7"
out=$(pm "$C"); rc=$?
[ "$rc" = 0 ] && [ "$(ctip)" = "$(git -C "$C" rev-parse HEAD)" ] && ok "P8b the same commit with a trailer lands" || no "P8b did not land (rc $rc): $out"
git -C "$C" checkout -q -b br
echo y > "$C/scripts/git-hooks/hook-b"; git -C "$C" add scripts/git-hooks/hook-b; git -C "$C" commit -qm "branch guard commit, no trailer"
git -C "$C" checkout -q main
git -C "$C" merge -q --no-ff br -m "merge br" -m "Custody-Read: 01M9S273K5AA569F4SXY4PHVH7"
before=$(ctip); out=$(pm "$C"); rc=$?
[ "$rc" = 2 ] && [ "$(ctip)" = "$before" ] && printf '%s' "$out" | grep -q "MISSING" && ok "P8c a merge carrying the trailer over an untrailered branch commit (the 12-13 red): refused" || no "P8c not refused (rc $rc): $out"
git -C "$C" reset -q --keep "$before"
git -C "$C" merge -q --squash br; git -C "$C" commit -qm "squash br" -m "Custody-Read: 01M9S273K5AA569F4SXY4PHVH7"
out=$(pm "$C"); rc=$?
[ "$rc" = 0 ] && [ "$(ctip)" = "$(git -C "$C" rev-parse HEAD)" ] && ok "P8d the same branch as one squash with the trailer lands" || no "P8d did not land (rc $rc): $out"
out=$(pm "$T/a"); rc=$?
printf '%s' "$out" | grep -q "custody" && no "P8e a tree without the checker mentioned custody: $out" || ok "P8e a tree without the checker skips the check quietly"

echo "════════ RESULT: $PASS passed, $FAIL failed ════════"
[ "$FAIL" = 0 ]
