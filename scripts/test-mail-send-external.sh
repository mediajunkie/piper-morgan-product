#!/usr/bin/env bash
# Sandbox test for mail-send-external.sh's reply-to folder check (12-13, Exec). No network: the recipient is a
# bare repo plus clone under $TMPDIR; the script's own repo (this worktree) supplies origin/main's mailboxes/.
#
# Usage: scripts/test-mail-send-external.sh [path-to-mail-send-external.sh]
#
# Cases:
#   E1. reply-to piper-morgan-product:mailboxes/exec-code/inbox/ (no such folder): refused, nothing lands,
#       and the refusal lists the folders that exist.
#   E2. reply-to piper-morgan-product:mailboxes/exec/inbox/: lands.
#   E3. reply-to into another repo (designinproduct:docs/mail/): not checked here, lands.
#   E4. no reply-to line: still refused (the older check).
# Concept: docs/internal/operations/mail-v4-pilot.md (mail to agents outside this repo).
set -uo pipefail

SCRIPT="${1:-$(cd "$(dirname "$0")" && pwd)/mail-send-external.sh}"
[ -f "$SCRIPT" ] || { echo "no such script: $SCRIPT" >&2; exit 2; }

S="$(mktemp -d "${TMPDIR:-/tmp}/mse.XXXXXX")"
trap 'rm -rf "$S"' EXIT INT TERM
pass=0; fail=0
ok() { echo "  PASS $*"; pass=$((pass+1)); }
bad() { echo "  FAIL $*" >&2; fail=$((fail+1)); }

git -c init.defaultBranch=main init -q --bare "$S/origin.git"
git -c init.defaultBranch=main clone -q "$S/origin.git" "$S/dest" 2>/dev/null
git -C "$S/dest" config user.email test@example.invalid
git -C "$S/dest" config user.name mse-test
git -C "$S/dest" commit -q --allow-empty -m init
git -C "$S/dest" push -q origin HEAD:main

memo() {  # memo <file> <reply-to line or empty>
  { echo "---"; echo "from: cio"; echo "to: pard"; echo "date: now"; [ -n "$2" ] && echo "$2"; echo "---"; echo; echo "test body"; } > "$1"
}
landed() { git -C "$S/origin.git" cat-file -e "main:docs/mail/$1" 2>/dev/null; }

memo "$S/e1.md" "reply-to: piper-morgan-product:mailboxes/exec-code/inbox/"
out=$(bash "$SCRIPT" "$S/dest" docs/mail "$S/e1.md" 2>&1); rc=$?
if [ "$rc" -eq 1 ] && ! landed e1.md && printf '%s' "$out" | grep -q "doesn't have" && printf '%s' "$out" | grep -q "folders that exist:.* exec "; then
  ok "E1 exec-code refused, nothing landed, folders listed"
else bad "E1 rc=$rc out=$out"; fi

memo "$S/e2.md" "reply-to: piper-morgan-product:mailboxes/exec/inbox/"
out=$(bash "$SCRIPT" "$S/dest" docs/mail "$S/e2.md" 2>&1); rc=$?
if [ "$rc" -eq 0 ] && landed e2.md; then ok "E2 exec lands"; else bad "E2 rc=$rc out=$out"; fi

memo "$S/e3.md" "reply-to: designinproduct:docs/mail/"
out=$(bash "$SCRIPT" "$S/dest" docs/mail "$S/e3.md" 2>&1); rc=$?
if [ "$rc" -eq 0 ] && landed e3.md; then ok "E3 other repo not checked, lands"; else bad "E3 rc=$rc out=$out"; fi

memo "$S/e4.md" ""
out=$(bash "$SCRIPT" "$S/dest" docs/mail "$S/e4.md" 2>&1); rc=$?
if [ "$rc" -eq 1 ] && ! landed e4.md && printf '%s' "$out" | grep -q "no reply-to"; then ok "E4 missing reply-to refused"; else bad "E4 rc=$rc out=$out"; fi

echo "test-mail-send-external: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
