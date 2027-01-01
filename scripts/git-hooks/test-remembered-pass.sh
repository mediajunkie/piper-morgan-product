#!/usr/bin/env bash
# Synthetic end-to-end test of the remembered pass in scripts/git-hooks/pre-push (standing row 9u).
# Usage: scripts/git-hooks/test-remembered-pass.sh <new empty scratch dir> scripts/git-hooks/pre-push
# Builds a bare remote and a seat clone whose gates and smoke are stand-ins that count their runs,
# and a second clone that lands a log while the gates run (the lost race).
# Touches nothing outside the scratch dir.
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 5, pushing to main under contention)
set -u
S="$1"; HOOK="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
mkdir -p "$S" && cd "$S" || exit 2
S="$(pwd)"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
pass=0; fail=0
ok()  { echo "PASS $1"; pass=$((pass+1)); }
bad() { echo "FAIL $1"; fail=$((fail+1)); }
gates_runs() { wc -l < "$S/gates.count" 2>/dev/null | tr -d ' ' || echo 0; }
smoke_runs() { wc -l < "$S/smoke.count" 2>/dev/null | tr -d ' ' || echo 0; }
light_runs() { wc -l < "$S/light.count" 2>/dev/null | tr -d ' ' || echo 0; }
arch_runs()  { wc -l < "$S/arch.count" 2>/dev/null | tr -d ' ' || echo 0; }
names_runs() { wc -l < "$S/names.count" 2>/dev/null | tr -d ' ' || echo 0; }
named_runs() { wc -l < "$S/named.count" 2>/dev/null | tr -d ' ' || echo 0; }
: > "$S/gates.count"; : > "$S/smoke.count"; : > "$S/light.count"; : > "$S/arch.count"; : > "$S/names.count"; : > "$S/named.count"

git init -q --bare -b main remote.git
git init -q -b main seed
cd seed
git remote add origin ../remote.git
mkdir -p scripts tests dev/2026/11/16 dev/active mailboxes/x/inbox
# Stand-in gates: count the run; fail when the tree holds a file named FAIL-GATE.
cat > scripts/run-push-gates.sh <<EOS
#!/usr/bin/env bash
# The narrowed run (the three lints that read dated logs and mail): counted on its own, and it
# fails when a dated log or a mail file holds the marker CREDENTIAL-SHAPE.
case " \$* " in *" --logs-and-mail "*)
  echo run >> "$S/light.count"
  if grep -rq "CREDENTIAL-SHAPE" dev/2026 mailboxes 2>/dev/null; then
    echo "FAIL  stand-in bearer lint"; echo "run-push-gates: 3 gates, 2 passed, 1 failed, 0 unchecked"; exit 1
  fi
  echo "run-push-gates: 3 gates, 3 passed, 0 failed, 0 unchecked"; exit 0 ;;
esac
echo run >> "$S/gates.count"
# While the gates "run", another seat lands a dated log and a mail file on main (the race).
if [ -e "$S/race" ]; then
  rm -f "$S/race"
  ( cd "$S/other" && git pull -q origin main && echo r >> dev/2026/11/16/other-log.md && echo r >> mailboxes/x/inbox/o.md \
    && git add -A && git commit -qm "log race" && git push -q origin HEAD:main ) >/dev/null 2>&1
fi
if [ -e scripts/FAIL-GATE ]; then echo "FAIL  stand-in"; echo "run-push-gates: 1 gates, 0 passed, 1 failed, 0 unchecked"; exit 1; fi
echo "run-push-gates: 1 gates, 1 passed, 0 failed, 0 unchecked"
EOS
# Stand-in pytest env: a "python" that counts the run and prints a passing summary. A smoke run
# (`-m smoke`) counts in smoke.count; any other run is the named-tests run (2637), counted in
# named.count, and fails while $S/NAMED-FAIL exists.
cat > scripts/fake-python <<EOS
#!/usr/bin/env bash
# The 12-13 incident, staged: with $S/WRITE-TEMP it makes a temp repo and sets user.email there
# (under an inherited GIT_DIR that lands in the seat's real config); with $S/WRITE-REAL it sets
# user.email in the repo it runs in (the tripwire's case).
if [ -e "$S/WRITE-TEMP" ]; then ( d=\$(mktemp -d "$S/tmprepo.XXXX"); cd "\$d" && git init -q && git config user.email evil@temp ); fi
if [ -e "$S/WRITE-REAL" ]; then git config user.email evil@real; fi
if [ -e "$S/WRITE-ALIAS" ]; then git config alias.zz "!echo SECRETVALUE"; fi
if [ -e "$S/WRITE-BRANCH" ]; then git config branch.neighbour.remote origin; fi
if [ -e "$S/WRITE-REMOTE" ]; then git config remote.origin.url https://tok:SECRETVALUE@example.invalid/r.git; fi
# Records any lock fd (8: named run, 9: smoke) it inherited, in $S/fds (Arch 01M9RE1522).
for fd in 8 9; do [ -e /dev/fd/\$fd ] && echo "\$fd \$*" >> "$S/fds"; done
case " \$* " in
  *" -m smoke "*) echo run >> "$S/smoke.count"; echo "1 passed in 0.01s" ;;
  *) echo run >> "$S/named.count"
     if [ -e "$S/NAMED-FAIL" ]; then echo "FAILED tests/unit/test_x.py::t - stand-in"; echo "1 failed in 0.01s"; exit 1; fi
     if [ -e "$S/NAMED-EMPTY" ]; then echo "no tests ran in 0.01s"; exit 5; fi
     echo "2 passed in 0.01s" ;;
esac
EOS
cat > scripts/ensure-pytest-env.sh <<'EOS'
#!/usr/bin/env bash
echo "$(cd "$(dirname "$0")" && pwd)/fake-python"
EOS
# Stand-in architecture check (row 9v): count the run; fail when templates/FAIL-ARCH exists.
cat > scripts/run-push-arch-tests.sh <<EOS
#!/usr/bin/env bash
if [ "\${1:-}" = "--names-only" ]; then
  echo run >> "$S/names.count"
  if git ls-files | grep -q "\.bak\$"; then echo "FAILED stand-in shadow file"; echo "run-push-arch-tests: FAILED (1 failed)"; exit 1; fi
  echo "run-push-arch-tests: passed (1 passed)"; exit 0
fi
echo run >> "$S/arch.count"
# Stand-in for the docs-read audit (2648): the real audit creates its file at startup and writes
# each docs/ read; here templates/READS-DOCS makes the run "read" one.
if [ -n "\${PIPER_SMOKE_DOCS_OUT:-}" ] && [ -n "\${PIPER_ARCH_DOCS_AUDIT:-}" ]; then
  : > "\$PIPER_SMOKE_DOCS_OUT"
  [ -e templates/READS-DOCS ] && echo docs/notes.md >> "\$PIPER_SMOKE_DOCS_OUT"
fi
if [ -e templates/FAIL-ARCH ]; then echo "FAILED tests/stand-in"; echo "run-push-arch-tests: FAILED (1 failed)"; exit 1; fi
echo "run-push-arch-tests: passed (1 passed)"
EOS
chmod +x scripts/run-push-gates.sh scripts/fake-python scripts/ensure-pytest-env.sh scripts/run-push-arch-tests.sh
echo a > tests/test_a.py; echo log > dev/2026/11/16/a-log.md; echo s > dev/active/standing.md; echo m > mailboxes/x/inbox/m.md
git add -A; git commit -qm seed; git push -q origin main
cd ..

git clone -q remote.git seat; git clone -q remote.git other
for c in seat other; do cp "$HOOK" $c/.git/hooks/pre-push; chmod +x $c/.git/hooks/pre-push; done

cd seat
# T1: a code push runs both checks once and records the pass.
echo b > tests/test_b.py; git add -A; git commit -qm code
touch "$S/race"
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -ne 0 ] && [ "$(gates_runs)" = 1 ] && [ "$(smoke_runs)" = 1 ]; then ok "T1 first push runs gates and smoke once, then loses the race"; else bad "T1 rc=$rc gates=$(gates_runs) smoke=$(smoke_runs): $out"; fi

# T2: the retry after merging another seat's log is not re-run, and lands.
git fetch -q origin; git merge -q --no-edit origin/main
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = 1 ] && [ "$(smoke_runs)" = 1 ] && [ "$(light_runs)" = 1 ] && printf '%s' "$out" | grep -q "gates already passed" && printf '%s' "$out" | grep -q "smoke already passed"; then ok "T2 retry after a log-only merge: remembered, not re-run, landed"; else bad "T2 rc=$rc gates=$(gates_runs) smoke=$(smoke_runs): $out"; fi
grep -q "outcome=gates-cached" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" && grep -q "outcome=smoke-cached" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" && ok "T2b both skips are logged" || bad "T2b log lines"

# T3: any change outside dated logs and mail makes a new key and a full run.
echo c > tests/test_c.py; git add -A; git commit -qm code2
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = 2 ] && [ "$(smoke_runs)" = 2 ]; then ok "T3 a new code change runs both again"; else bad "T3 rc=$rc gates=$(gates_runs) smoke=$(smoke_runs): $out"; fi

# T4: a change under dev/active (not a dated log) also makes a new key.
echo d > tests/test_d.py; git add -A; git commit -qm code3
git push -q origin HEAD:main 2>/dev/null; g=$(gates_runs)
echo more >> dev/active/standing.md; echo e > tests/test_e.py; git add -A; git commit -qm "standing + code"
out=$(git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = $((g+1)) ]; then ok "T4 dev/active is part of the key"; else bad "T4 rc=$rc gates=$(gates_runs) g=$g"; fi

# T5: a failing gate is never remembered.
touch scripts/FAIL-GATE; git add -A; git commit -qm "bad gate"
g=$(gates_runs)
out=$(git push origin HEAD:main 2>&1); rc1=$?
out=$(git push origin HEAD:main 2>&1); rc2=$?
if [ $rc1 -ne 0 ] && [ $rc2 -ne 0 ] && [ "$(gates_runs)" = $((g+2)) ]; then ok "T5 a failed gate blocks twice and is run twice"; else bad "T5 rc1=$rc1 rc2=$rc2 gates=$(gates_runs) g=$g"; fi
git rm -q scripts/FAIL-GATE; git commit -qm "fix gate"; git push -q origin HEAD:main 2>/dev/null

# T6: pushing a commit that is not checked out is refused: nothing runs, nothing lands, it is logged
# (Lead and Arch, 2026-11-23; a warning until then).
git checkout -q -b side; echo f > tests/test_f.py; git add -A; git commit -qm side; SIDE=$(git rev-parse HEAD)
git checkout -q main 2>/dev/null || git checkout -q -
g=$(gates_runs); sm=$(smoke_runs); ar=$(arch_runs)
out=$(git push origin "$SIDE:refs/heads/side" 2>&1); rc=$?
landed=$(git ls-remote origin refs/heads/side | wc -l | tr -d ' ')
logged=$(grep -c "outcome=not-checked-out-refused pushed=$SIDE" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" 2>/dev/null || echo 0)
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "is not the one checked out" && [ "$(gates_runs)" = "$g" ] && [ "$(smoke_runs)" = "$sm" ] && [ "$(arch_runs)" = "$ar" ] && [ "$landed" = 0 ] && [ "$logged" = 1 ]; then ok "T6 a commit that is not checked out: refused, nothing run, logged"; else bad "T6 rc=$rc gates=$(gates_runs) g=$g landed=$landed logged=$logged: $out"; fi
# T6b: the same commit, checked out, goes through.
git checkout -q side; g=$(gates_runs)
out=$(git push origin HEAD:refs/heads/side 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = $((g+1)) ]; then ok "T6b the same commit checked out is pushed and checked"; else bad "T6b rc=$rc gates=$(gates_runs) g=$g: $out"; fi
git checkout -q main 2>/dev/null || git checkout -q -

# T7: a dirty tree is not recorded.
git checkout -q side; echo g > tests/test_g.py; git add -A; git commit -qm side2
echo stray > stray.txt
g=$(gates_runs)
git push -q origin HEAD:refs/heads/side3 2>/dev/null; git push -q origin HEAD:refs/heads/side4 2>/dev/null
if [ "$(gates_runs)" = $((g+2)) ]; then ok "T7 a dirty tree's pass is not remembered"; else bad "T7 gates=$(gates_runs) g=$g"; fi
# T7b (2648): the skip says why, once per push, naming the first dirty path.
nr=$(grep -c "outcome=pass-not-recorded kind=gates reason=dirty first=stray.txt" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" 2>/dev/null || echo 0)
if [ "$nr" = 2 ]; then ok "T7b a skipped record is logged with its reason, once per push"; else bad "T7b pass-not-recorded lines=$nr (want 2)"; fi
rm stray.txt

# T8: PIPER_PREPUSH_NO_CACHE=1 forces a full run.
git push -q origin HEAD:refs/heads/side5 2>/dev/null; g=$(gates_runs)
PIPER_PREPUSH_NO_CACHE=1 git push -q origin HEAD:refs/heads/side6 2>/dev/null
if [ "$(gates_runs)" = $((g+1)) ]; then ok "T8 PIPER_PREPUSH_NO_CACHE=1 runs the gates again"; else bad "T8 gates=$(gates_runs) g=$g"; fi

# T9: a pass older than the window is not honoured.
pf="$(git rev-parse --git-common-dir)/piper-prepush-pass.log"
sed -i.bak -E 's/^ts=[0-9]+ /ts=1000 /' "$pf"
g=$(gates_runs)
git push -q origin HEAD:refs/heads/side7 2>/dev/null
if [ "$(gates_runs)" = $((g+1)) ]; then ok "T9 a pass outside the 30-minute window is run again"; else bad "T9 gates=$(gates_runs) g=$g"; fi

# T10 (Lead's condition): a retry whose only change is a dated log holding a credential-shaped
# string is blocked by the narrowed lints, and the full gates are still not re-run.
echo h > tests/test_h.py; git add -A; git commit -qm code-h
git push -q origin HEAD:refs/heads/side8 2>/dev/null
g=$(gates_runs); l=$(light_runs)
echo "pasted CREDENTIAL-SHAPE here" >> dev/2026/11/16/a-log.md; git add -A; git commit -qm "log with a credential shape"
out=$(git push origin HEAD:refs/heads/side9 2>&1); rc=$?
if [ $rc -ne 0 ] && [ "$(gates_runs)" = "$g" ] && [ "$(light_runs)" = $((l+1)) ] && printf '%s' "$out" | grep -q "reads session logs and mail FAILED"; then ok "T10 a credential shape in a dated log blocks a remembered pass; full gates not re-run"; else bad "T10 rc=$rc gates=$(gates_runs) g=$g light=$(light_runs) l=$l: $out"; fi
grep -q "outcome=gates-cached-lint-fail" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" && ok "T10b the block is logged" || bad "T10b log line"

# T11: with the string removed, the same remembered pass lets the push through.
sed -i.bak '/CREDENTIAL-SHAPE/d' dev/2026/11/16/a-log.md; rm -f dev/2026/11/16/a-log.md.bak; git add -A; git commit -qm "log cleaned"
out=$(git push origin HEAD:refs/heads/side9 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = "$g" ]; then ok "T11 cleaned log: remembered pass honoured, landed"; else bad "T11 rc=$rc gates=$(gates_runs) g=$g: $out"; fi

# T12: the not-checked-out warning is logged.
grep -q "outcome=not-checked-out" "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log" && ok "T12 a push of a commit that is not checked out is logged" || bad "T12 log line"

# --- The architecture check (row 9v) ---
LOG="$(git rev-parse --git-common-dir)/piper-prepush-smoke.log"
# T13: a tests-only push does not run the architecture check.
a=$(arch_runs); echo i > tests/test_i.py; git add -A; git commit -qm code-i
git push -q origin HEAD:refs/heads/a1 2>/dev/null
if [ "$(arch_runs)" = "$a" ]; then ok "T13 a tests-only push does not run the architecture check"; else bad "T13 arch=$(arch_runs) a=$a"; fi

# T14: a templates-only push runs the gates and the architecture check, and not the smoke.
# (Land what is here on main first, so the next push's diff from origin/main is the template alone.)
git push -q origin HEAD:main 2>/dev/null; git fetch -q origin
mkdir -p templates; echo t > templates/page.html; git add -A; git commit -qm template
g=$(gates_runs); a=$(arch_runs); s=$(smoke_runs)
out=$(git push origin HEAD:refs/heads/a2 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(gates_runs)" = $((g+1)) ] && [ "$(arch_runs)" = $((a+1)) ] && [ "$(smoke_runs)" = "$s" ]; then ok "T14 a templates-only push runs the gates and the architecture check, no smoke"; else bad "T14 rc=$rc gates=$(gates_runs)/$g arch=$(arch_runs)/$a smoke=$(smoke_runs)/$s: $out"; fi
grep -q "outcome=arch-pass" "$LOG" && ok "T14b the pass is logged" || bad "T14b log line"

# T15: the same content pushed again is remembered: not re-run.
a=$(arch_runs)
out=$(git push origin HEAD:refs/heads/a3 2>&1)
if [ "$(arch_runs)" = "$a" ] && printf '%s' "$out" | grep -q "architecture check already passed"; then ok "T15 a remembered architecture pass is not re-run"; else bad "T15 arch=$(arch_runs) a=$a: $out"; fi

# T16: a failing architecture check blocks the push, and the smoke never starts.
echo x > templates/FAIL-ARCH; echo w > web_marker; mkdir -p web; echo w > web/app.py; git add -A; git commit -qm "bad template"
a=$(arch_runs); s=$(smoke_runs)
out=$(git push origin HEAD:refs/heads/a4 2>&1); rc=$?
if [ $rc -ne 0 ] && [ "$(arch_runs)" = $((a+1)) ] && [ "$(smoke_runs)" = "$s" ] && printf '%s' "$out" | grep -q "architecture check FAILED"; then ok "T16 a failing architecture check blocks the push before the smoke"; else bad "T16 rc=$rc arch=$(arch_runs)/$a smoke=$(smoke_runs)/$s: $out"; fi
grep -q "outcome=arch-fail" "$LOG" && ok "T16b the block is logged" || bad "T16b log line"

# T17: a failed check is not remembered: the retry runs it again.
a=$(arch_runs); git push -q origin HEAD:refs/heads/a5 2>/dev/null
if [ "$(arch_runs)" = $((a+1)) ]; then ok "T17 a failed architecture check is run again on retry"; else bad "T17 arch=$(arch_runs) a=$a"; fi

# T18: PIPER_SKIP_PUSH_GATES=1 skips it, loudly, and logs the skip.
a=$(arch_runs)
out=$(PIPER_SKIP_PUSH_GATES=1 git push origin HEAD:refs/heads/a6 2>&1)
if [ "$(arch_runs)" = "$a" ] && printf '%s' "$out" | grep -q "architecture check SKIPPED" && grep -q "outcome=arch-skip" "$LOG"; then ok "T18 the skip variable skips the architecture check and logs it"; else bad "T18 arch=$(arch_runs) a=$a: $out"; fi

# T19 (Arch's finding): a retry whose only change is a backup-named file in a dated log folder
# keeps the key; the remembered pass still runs the file-name ratchet, which blocks it.
git rm -q templates/FAIL-ARCH; git commit -qm "template fixed"
git push -q origin HEAD:refs/heads/a7 2>/dev/null
a=$(arch_runs); n=$(names_runs)
echo old > dev/2026/11/16/a-log.md.bak; git add -A; git commit -qm "a backup-named file in a dated log folder"
out=$(git push origin HEAD:refs/heads/a8 2>&1); rc=$?
if [ $rc -ne 0 ] && [ "$(arch_runs)" = "$a" ] && [ "$(names_runs)" -gt "$n" ] && printf '%s' "$out" | grep -q "file-name ratchet"; then ok "T19 a backup-named file in a dated log blocks a remembered pass; the full check is not re-run"; else bad "T19 rc=$rc arch=$(arch_runs)/$a names=$(names_runs)/$n: $out"; fi
grep -q "outcome=arch-cached-names-fail" "$LOG" && ok "T19b the block is logged" || bad "T19b log line"

# T20: with the file removed, the remembered pass lets the push through.
git rm -q dev/2026/11/16/a-log.md.bak; git commit -qm "backup file removed"
out=$(git push origin HEAD:refs/heads/a8 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(arch_runs)" = "$a" ]; then ok "T20 file removed: remembered pass honoured, landed"; else bad "T20 rc=$rc arch=$(arch_runs)/$a: $out"; fi

# --- The architecture check's docs-free key (2648) ---
# T21: an architecture run whose audit saw no docs/ read records the docs-free pass too.
git push -q origin HEAD:main 2>/dev/null; git fetch -q origin
echo t2 > templates/page2.html; git add -A; git commit -qm template2
a=$(arch_runs)
out=$(git push origin HEAD:refs/heads/d1 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(arch_runs)" = $((a+1)) ] && grep -qE "outcome=arch-pass duration=[0-9]+s docs_reads=0 " "$LOG" && grep -q "kind=arch-nodocs" "$(git rev-parse --git-common-dir)/piper-prepush-pass.log"; then ok "T21 an audited run with no docs/ read records the docs-free pass"; else bad "T21 rc=$rc arch=$(arch_runs)/$a: $out"; fi
# T22: a retry whose only change is under docs/ is not re-run; the file-name ratchet still runs.
mkdir -p docs; echo n >> docs/notes.md; git add -A; git commit -qm "docs only"
a=$(arch_runs); n=$(names_runs)
out=$(git push origin HEAD:refs/heads/d2 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(arch_runs)" = "$a" ] && [ "$(names_runs)" -gt "$n" ] && grep -q "outcome=arch-cached-nodocs" "$LOG"; then ok "T22 a docs-only change: the docs-free pass is honoured, the ratchet runs"; else bad "T22 rc=$rc arch=$(arch_runs)/$a names=$(names_runs)/$n: $out"; fi
# T23: a run that read docs/ records no docs-free pass, so the next docs-only change runs it again.
echo r > templates/READS-DOCS; git add -A; git commit -qm "a run that reads docs"
git push -q origin HEAD:refs/heads/d3 2>/dev/null
grep -qE "outcome=arch-pass duration=[0-9]+s docs_reads=1 docs_first=docs/notes.md " "$LOG" && ok "T23 a run that read docs/ says so in its log line" || bad "T23 log line"
echo n2 >> docs/notes.md; git add -A; git commit -qm "docs only, after a reading run"
a=$(arch_runs)
git push -q origin HEAD:refs/heads/d4 2>/dev/null
if [ "$(arch_runs)" = $((a+1)) ]; then ok "T23b after a run that read docs/, a docs-only change runs it again"; else bad "T23b arch=$(arch_runs)/$a"; fi
# T24: a change outside docs/ runs it again.
git rm -q templates/READS-DOCS; git commit -qm "stop reading"; git push -q origin HEAD:refs/heads/d5 2>/dev/null
echo t3 > templates/page3.html; git add -A; git commit -qm template3
a=$(arch_runs)
git push -q origin HEAD:refs/heads/d6 2>/dev/null
if [ "$(arch_runs)" = $((a+1)) ]; then ok "T24 a template change runs it again"; else bad "T24 arch=$(arch_runs)/$a"; fi

# --- Tests that name a pushed file (2637) ---
# A stand-in selector prints the lines of $S/named.list (one test file each). Committed, so the tree
# is clean and a pass can be recorded.
git push -q origin HEAD:main 2>/dev/null; git fetch -q origin
cat > scripts/tests-naming.py <<EOS
#!/usr/bin/env python3
import sys
sys.stderr.write("tests-naming: stand-in\\n")
print(open("$S/named.list").read(), end="")
EOS
printf 'tests/unit/test_one.py\ntests/unit/test_two.py\n' > "$S/named.list"
echo n1 > scripts/n1.sh; git add -A; git commit -qm "selector stand-in and a script"
nr=$(named_runs)
out=$(git push origin HEAD:refs/heads/n1 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = $((nr+1)) ] && printf '%s' "$out" | grep -q "2 test file(s) naming the pushed files passed" && grep -q "outcome=named-pass .*files=2" "$LOG"; then ok "N1 a scripts/ push runs the test files that name it (the smoke doesn't trigger)"; else bad "N1 rc=$rc named=$(named_runs)/$nr: $out"; fi
# N2: the same content again: remembered, not re-run.
nr=$(named_runs)
out=$(git push origin HEAD:refs/heads/n2 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && printf '%s' "$out" | grep -q "naming the pushed files already passed" && grep -q "outcome=named-cached" "$LOG"; then ok "N2 the same content: remembered, not re-run"; else bad "N2 rc=$rc named=$(named_runs)/$nr: $out"; fi
# N3: over the bound: none run, the count and the list printed, the push goes through.
: > "$S/named.list"; for i in $(seq 1 30); do echo "tests/unit/test_$i.py" >> "$S/named.list"; done
echo n3 > scripts/n3.sh; git add -A; git commit -qm n3
nr=$(named_runs)
out=$(git push origin HEAD:refs/heads/n3 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && printf '%s' "$out" | grep -q "30 test files under tests/unit name the pushed files, over the bound of 25" && printf '%s' "$out" | grep -q "tests/unit/test_30.py" && grep -q "outcome=named-over-bound .*files=30 bound=25" "$LOG"; then ok "N3 over the bound: not run, said with the count and the list"; else bad "N3 rc=$rc named=$(named_runs)/$nr: $out"; fi
# N4: a failing named test blocks the push and is logged.
printf 'tests/unit/test_one.py\n' > "$S/named.list"; touch "$S/NAMED-FAIL"
echo n4 > scripts/n4.sh; git add -A; git commit -qm n4
out=$(git push origin HEAD:refs/heads/n4 2>&1); rc=$?
landed=$(git ls-remote origin refs/heads/n4 | wc -l | tr -d ' ')
if [ $rc -ne 0 ] && [ "$landed" = 0 ] && printf '%s' "$out" | grep -q "a test that names a pushed file FAILED" && grep -q "outcome=named-fail" "$LOG"; then ok "N4 a failing named test blocks the push"; else bad "N4 rc=$rc landed=$landed: $out"; fi
# N4b (tests-first, CIO 2027-01-01; HOST 01MB9ETJ6R): a tests-only push to tests-first/… whose tip
# carries Tests-First: warns, lands, and is logged. The ref first gets the current tip (gates skipped,
# so the failing test isn't run), so the pushed range is one tests-only commit. Reset back afterwards.
n4tip=$(git rev-parse HEAD)
for r in tests-first/a other/b tests-first/c; do PIPER_SKIP_PUSH_GATES=1 git push -q origin HEAD:refs/heads/$r 2>/dev/null; done
echo tf > tests/test_tf.py; git add -A; git commit -qm "tests first" -m "Tests-First: pending"
out=$(git push origin HEAD:refs/heads/tests-first/a 2>&1); rc=$?
landed=$(git ls-remote origin refs/heads/tests-first/a | awk '{print $1}')
if [ $rc -eq 0 ] && [ "$landed" = "$(git rev-parse HEAD)" ] && printf '%s' "$out" | grep -q "TESTS-FIRST EXEMPTION USED" && grep -q "outcome=named-fail-testsfirst" "$LOG"; then ok "N4b tests-first/ + trailer + tests only: warns, lands, logged"; else bad "N4b rc=$rc: $out"; fi
# N4c: the same commit to a branch without the tests-first/ prefix blocks.
out=$(git push origin HEAD:refs/heads/other/b 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "a test that names a pushed file FAILED"; then ok "N4c without the tests-first/ prefix it blocks"; else bad "N4c rc=$rc: $out"; fi
# N4d: the same commit pushed with main in the same push blocks.
out=$(git push origin HEAD:refs/heads/tests-first/c HEAD:main 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "a test that names a pushed file FAILED"; then ok "N4d a push that includes main blocks"; else bad "N4d rc=$rc: $out"; fi
# N4e: a tests-only commit without the trailer blocks.
git commit -q --amend -m "tests first, no trailer"
out=$(git push origin HEAD:refs/heads/tests-first/c 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "a test that names a pushed file FAILED"; then ok "N4e without a Tests-First: trailer it blocks"; else bad "N4e rc=$rc: $out"; fi
# N4f: with the trailer but a file outside tests/, it blocks.
echo tf > scripts/tf.sh; git add -A; git commit -q --amend -m "tests and a script" -m "Tests-First: pending"
out=$(git push origin HEAD:refs/heads/tests-first/c 2>&1); rc=$?
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "a test that names a pushed file FAILED"; then ok "N4f a file outside tests/ blocks"; else bad "N4f rc=$rc: $out"; fi
git reset -q --keep "$n4tip"
# N5: PIPER_SKIP_PUSH_GATES=1 skips it with the gates, logged.
nr=$(named_runs)
out=$(PIPER_SKIP_PUSH_GATES=1 git push origin HEAD:refs/heads/n5 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && grep -q "outcome=named-skip" "$LOG"; then ok "N5 the gates' skip skips it too, logged"; else bad "N5 rc=$rc named=$(named_runs)/$nr: $out"; fi
rm -f "$S/NAMED-FAIL"
# N7: pytest exit 5 (nothing collected) is a pass, logged, and remembered.
printf 'tests/unit/test_one.py\n' > "$S/named.list"; touch "$S/NAMED-EMPTY"
echo n7 > scripts/n7.sh; git add -A; git commit -qm n7
out=$(git push origin HEAD:refs/heads/n7 2>&1); rc=$?
if [ $rc -eq 0 ] && printf '%s' "$out" | grep -q "collected no tests" && grep -q "outcome=named-pass .*collected=0" "$LOG"; then ok "N7 exit 5 (nothing collected) passes"; else bad "N7 rc=$rc: $out"; fi
rm -f "$S/NAMED-EMPTY"
# N8: PIPER_SKIP_NAMED_TESTS=1 skips this section alone: the gates still run.
echo n8 > scripts/n8.sh; git add -A; git commit -qm n8
nr=$(named_runs); g=$(gates_runs)
out=$(PIPER_SKIP_NAMED_TESTS=1 git push origin HEAD:refs/heads/n8 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && [ "$(gates_runs)" = $((g+1)) ] && printf '%s' "$out" | grep -q "PIPER_SKIP_NAMED_TESTS"; then ok "N8 the narrow skip: named tests skipped, gates still run"; else bad "N8 rc=$rc named=$(named_runs)/$nr gates=$(gates_runs)/$g: $out"; fi
# N9: the smoke's lock busy: not run, not blocked, logged named-unchecked reason=lock_busy (fail open).
LOCKDIR="$(git rev-parse --git-common-dir)/piper-prepush-smoke.lock"
mkdir "$LOCKDIR"; echo n9 > scripts/n9.sh; git add -A; git commit -qm n9
nr=$(named_runs)
out=$(PIPER_NAMED_LOCK_WAIT=2 git push origin HEAD:refs/heads/n9 2>&1); rc=$?
held=$([ -d "$LOCKDIR" ] && echo yes || echo no)
rmdir "$LOCKDIR" 2>/dev/null
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && [ "$held" = yes ] && printf '%s' "$out" | grep -q "lock was busy" && grep -q "outcome=named-unchecked .*reason=lock_busy files=" "$LOG"; then ok "N9 lock busy: not run, not blocked, logged; another seat's lock left alone"; else bad "N9 rc=$rc named=$(named_runs)/$nr held=$held: $out"; fi
# N10: after a named run the lock is released (the next push can take it).
echo n10 > scripts/n10.sh; git add -A; git commit -qm n10
out=$(git push origin HEAD:refs/heads/n10 2>&1); rc=$?
if [ $rc -eq 0 ] && [ ! -d "$LOCKDIR" ] && printf '%s' "$out" | grep -q "under the smoke's lock"; then ok "N10 the named run takes the lock and releases it"; else bad "N10 rc=$rc lockdir=$([ -d "$LOCKDIR" ] && echo left || echo gone): $out"; fi
# N11: a failing named test releases the lock too.
touch "$S/NAMED-FAIL"; echo n11 > scripts/n11.sh; git add -A; git commit -qm n11
out=$(git push origin HEAD:refs/heads/n11 2>&1); rc=$?
if [ $rc -ne 0 ] && [ ! -d "$LOCKDIR" ]; then ok "N11 a failed named run releases the lock"; else bad "N11 rc=$rc lockdir=$([ -d "$LOCKDIR" ] && echo left || echo gone)"; fi
rm -f "$S/NAMED-FAIL"; git reset -q --soft HEAD~1; git commit -qm "n11 again"
# N12: on a host with flock, pytest's children don't inherit the lock fd (8 named, 9 smoke):
# a test leaving a process alive would otherwise hold every seat's lock. A stand-in flock on PATH.
mkdir -p "$S/bin"; printf '#!/usr/bin/env bash\nexit 0\n' > "$S/bin/flock"; chmod +x "$S/bin/flock"
printf 'tests/unit/test_one.py\n' > "$S/named.list"; rm -f "$S/fds"
echo n12 > tests/test_n12.py; echo n12 > scripts/n12.sh; git add -A; git commit -qm n12
nr=$(named_runs); sr=$(smoke_runs)
out=$(PATH="$S/bin:$PATH" git push origin HEAD:main 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = $((nr+1)) ] && [ "$(smoke_runs)" = $((sr+1)) ] && [ -e "$(git rev-parse --git-common-dir)/piper-prepush-smoke.flock" ] && [ ! -s "$S/fds" ]; then ok "N12 flock host: neither pytest run inherits a lock fd"; else bad "N12 rc=$rc named=$(named_runs)/$nr smoke=$(smoke_runs)/$sr fds=$(cat "$S/fds" 2>/dev/null | cut -c1-40 | tr "\n" ";"): $out"; fi
# N13: from a worktree (where a hook's GIT_DIR is absolute, as on Amber), a test that makes a
# temp repo and sets its user.email leaves the seat's real config alone: the hook strips GIT_*.
git config user.email seat@real
git worktree add -q ../seatwt -b wtb 2>/dev/null
( cd ../seatwt
  printf 'tests/unit/test_one.py\n' > "$S/named.list"; touch "$S/WRITE-TEMP"
  echo n13 > tests/test_n13.py; echo n13 > scripts/n13.sh; git add -A; git commit -qm n13
  out=$(git push origin HEAD:refs/heads/n13 2>&1); rc=$?
  rm -f "$S/WRITE-TEMP"
  now=$(git config user.email); bare=$(git config core.bare)
  if [ $rc -eq 0 ] && [ "$now" = seat@real ] && [ "$bare" = false ] && ! grep -q "config-changed" "$LOG"; then echo "PASS N13 strip: a test's temp-repo git config stays in its temp repo"; else echo "FAIL N13 rc=$rc user.email=$now bare=$bare: $out"; fi
) > "$S/n13.out" 2>&1
cat "$S/n13.out"; grep -q "^PASS N13" "$S/n13.out" && pass=$((pass+1)) || fail=$((fail+1))
git config user.email seat@real
# N14: a test that writes the real repo's config is caught: restored, said, logged, push blocked.
touch "$S/WRITE-REAL"; echo n14 > scripts/n14.sh; git add -A; git commit -qm n14
out=$(git push origin HEAD:refs/heads/n14 2>&1); rc=$?
rm -f "$S/WRITE-REAL"
now=$(git config user.email)
if [ $rc -ne 0 ] && [ "$now" = seat@real ] && printf '%s' "$out" | grep -q "CHANGED the shared git config" && grep -q "outcome=named-config-changed" "$LOG" && ! printf '%s' "$out" | grep -q "evil@real"; then ok "N14 tripwire: config restored, push blocked, logged, no value printed"; else bad "N14 rc=$rc user.email=$now: $out"; fi
git reset -q --soft HEAD~1; git commit -qm "n14 again"
# N15: an unwatched key (an alias that runs code) is caught by the whole-file hash: blocked, its
# name printed, its value never; not restored (another seat may change the file at the same time).
touch "$S/WRITE-ALIAS"; echo n15 > scripts/n15.sh; git add -A; git commit -qm n15
out=$(git push origin HEAD:refs/heads/n15 2>&1); rc=$?
rm -f "$S/WRITE-ALIAS"
if [ $rc -ne 0 ] && printf '%s' "$out" | grep -q "Keys changed: alias.zz" && ! printf '%s' "$out" | grep -q SECRETVALUE; then ok "N15 whole-file: an unwatched key blocks, named, value not printed"; else bad "N15 rc=$rc: $out"; fi
git config --unset alias.zz; git reset -q --soft HEAD~1; git commit -qm "n15 again"
# N16: a branch.* entry written meanwhile (a neighbour's push -u) does not block.
touch "$S/WRITE-BRANCH"; echo n16 > scripts/n16.sh; git add -A; git commit -qm n16
out=$(git push origin HEAD:refs/heads/n16 2>&1); rc=$?
rm -f "$S/WRITE-BRANCH"
if [ $rc -eq 0 ] && ! printf '%s' "$out" | grep -q "CHANGED the shared"; then ok "N16 a branch.* write by a neighbour does not block"; else bad "N16 rc=$rc: $out"; fi
# N17: a watched remote URL is restored, and its value (which can hold a credential) never printed.
url0=$(git config remote.origin.url)
touch "$S/WRITE-REMOTE"; echo n17 > scripts/n17.sh; git add -A; git commit -qm n17
out=$(git push origin HEAD:refs/heads/n17 2>&1); rc=$?
rm -f "$S/WRITE-REMOTE"
if [ $rc -ne 0 ] && [ "$(git config remote.origin.url)" = "$url0" ] && printf '%s' "$out" | grep -q "restoring remote.origin.url" && ! printf '%s' "$out" | grep -q SECRETVALUE; then ok "N17 remote.origin.url restored, value not printed"; else bad "N17 rc=$rc url=$(git config remote.origin.url): $out"; fi
git config remote.origin.url "$url0"; git reset -q --soft HEAD~1; git commit -qm "n17 again"
# N6: no test names the pushed files: nothing run, logged.
: > "$S/named.list"; echo n6 > scripts/n6.sh; git add -A; git commit -qm n6
nr=$(named_runs)
out=$(git push origin HEAD:refs/heads/n6 2>&1); rc=$?
if [ $rc -eq 0 ] && [ "$(named_runs)" = "$nr" ] && grep -q "outcome=named-none" "$LOG"; then ok "N6 nothing names the pushed files: nothing run"; else bad "N6 rc=$rc named=$(named_runs)/$nr: $out"; fi

echo "remembered-pass: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
