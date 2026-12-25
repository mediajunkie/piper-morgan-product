#!/usr/bin/env bash
# test-mail-send-clone.sh — mail-send.sh in clone mode (issue 2600 step 4: Arch 01MAN8HMJ9, HOST 01MAN8KDK7).
# Concept: docs/internal/operations/mailboxes-private-move-plan-2026-12.md (step 4).
# Builds two throwaway origins in a temp dir: SRC (the public repo a seat works in) and MAIL (the private
# mail repo, cloned once). Never touches the real repos or real mail. Cases:
#   C1 a send lands on MAIL's origin, not SRC's, and the sender's own copy is deleted after the push
#   C2 Arch's test: GIT_DIR pointing at SRC still puts the blob and the commit in MAIL
#   C3 a missing path (a delete, or the delete half of a move) is refused
#   C4 a path already on MAIL's origin with other content is refused
#   C5 an SSH remote on the mail clone is refused (HOST 4)
#   C6 a missing clone stops loudly, and nothing reaches SRC's origin (HOST 4)
#   C7 MAIL_EDIT_EXISTING is refused in clone mode
#   C8 the roster check runs on the snapshot, against MAIL (made-up names)
#   C9 in-repo mode is unchanged: with no clone named, a send lands on SRC's origin
#   C10 a memo changed after the read is kept with a warning, and the pushed copy is the snapshot (Arch)
#   C11 a path with a '..' segment is refused before anything is read, sent or deleted (HOST)
set -uo pipefail

V3="$(cd "$(dirname "$0")" && pwd)/mail-send.sh"
SRC_SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=t@t
export PIPER_V3_FALLBACK="test-mail-send-clone.sh: v3 mechanics under test"
export PIPER_ROSTER_HASHES="${TMPDIR:-/tmp}/no-such-roster-hashes.json"
unset PIPER_MAILBOX_MODE PIPER_MAILBOX_REPO GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
T="$(mktemp -d "${TMPDIR:-/tmp}/mailclone-test.XXXXXX")"
trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
on(){ git -C "$1" fetch -q origin 2>/dev/null; git -C "$1" cat-file -e "origin/main:$2" 2>/dev/null; }

# ---- SRC origin (no mailboxes/, as after cutover) and one seat worktree ----
SRC_ORIGIN="$T/src.git"; git init --bare -q -b main "$SRC_ORIGIN"
git clone -q "$SRC_ORIGIN" "$T/seed-src" 2>/dev/null
printf 'mailboxes/\n' > "$T/seed-src/.gitignore"; printf 'code\n' > "$T/seed-src/README.md"
git -C "$T/seed-src" add .gitignore README.md; git -C "$T/seed-src" commit -qm seed; git -C "$T/seed-src" push -q origin HEAD:main
seat(){
    git clone -q "$SRC_ORIGIN" "$T/$1"; mkdir -p "$T/$1/scripts" "$T/$1/mailboxes/cxo/inbox"
    cp "$SRC_SCRIPTS"/check_autoclose_keywords.py "$SRC_SCRIPTS"/mailbox_bearer_lint.py "$SRC_SCRIPTS"/secret_shapes.py \
       "$SRC_SCRIPTS"/mailbox_filename_lint.py "$SRC_SCRIPTS"/stamp_check.py "$SRC_SCRIPTS"/draft_births.py \
       "$SRC_SCRIPTS"/session_trailers.sh "$SRC_SCRIPTS"/v4_route_hint.py "$SRC_SCRIPTS"/roster_name_check.py \
       "$SRC_SCRIPTS"/mailbox_root.py "$T/$1/scripts/"
}

# ---- MAIL origin (the private repo) and the one shared clone ----
MAIL_ORIGIN="$T/mail.git"; git init --bare -q -b main "$MAIL_ORIGIN"
git clone -q "$MAIL_ORIGIN" "$T/seed-mail" 2>/dev/null
mkdir -p "$T/seed-mail/mailboxes/cxo/inbox"; printf 'old\n' > "$T/seed-mail/mailboxes/cxo/inbox/taken.md"
git -C "$T/seed-mail" add mailboxes; git -C "$T/seed-mail" commit -qm seed; git -C "$T/seed-mail" push -q origin HEAD:main
git clone -q "$MAIL_ORIGIN" "$T/mailclone"
export PIPER_MAILBOX_REPO="$T/mailclone"
src_tip(){ git -C "$SRC_ORIGIN" rev-parse main; }

echo "── C1: a send lands on MAIL's origin, not SRC's; the sender's copy is deleted ──"
seat s1; before=$(src_tip)
printf 'hello\n' > "$T/s1/mailboxes/cxo/inbox/c1.md"
out=$(PIPER_REPO="$T/s1" bash "$V3" "mail(t): C1" mailboxes/cxo/inbox/c1.md 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "send exit 0" || { no "send exit $rc"; echo "$out" | sed 's/^/      /'; }
on "$T/mailclone" mailboxes/cxo/inbox/c1.md && ok "c1 on MAIL origin" || no "c1 NOT on MAIL origin"
[ "$(git -C "$T/mailclone" show origin/main:mailboxes/cxo/inbox/c1.md)" = "hello" ] && ok "content as written" || no "content differs"
[ "$(src_tip)" = "$before" ] && ok "SRC origin untouched" || no "SRC origin moved"
[ ! -e "$T/s1/mailboxes/cxo/inbox/c1.md" ] && ok "sender's copy deleted" || no "sender's copy left behind"
[ -z "$(git -C "$T/mailclone" status --porcelain)" ] && ok "clone working tree untouched" || no "clone working tree changed"

echo "── C2: GIT_DIR pointing at SRC still writes into MAIL (Arch) ──"
seat s2
printf 'via hook env\n' > "$T/s2/mailboxes/cxo/inbox/c2.md"
blob=$(git hash-object "$T/s2/mailboxes/cxo/inbox/c2.md"); idx_before=$(shasum "$T/s2/.git/index" | cut -d' ' -f1)
out=$(cd "$T/s2" && GIT_DIR="$T/s2/.git" GIT_WORK_TREE="$T/s2" GIT_INDEX_FILE="$T/s2/.git/index" \
      PIPER_REPO="$T/s2" bash "$V3" "mail(t): C2" mailboxes/cxo/inbox/c2.md 2>&1); rc=$?
[ "$rc" -eq 0 ] && ok "send exit 0" || { no "send exit $rc"; echo "$out" | sed 's/^/      /'; }
on "$T/mailclone" mailboxes/cxo/inbox/c2.md && ok "c2 on MAIL origin" || no "c2 NOT on MAIL origin"
git -C "$T/mailclone" cat-file -e "$blob" 2>/dev/null && ok "blob in MAIL's objects" || no "blob not in MAIL"
! git -C "$T/s2" cat-file -e "$blob" 2>/dev/null && ok "blob NOT in SRC's objects" || no "blob leaked into SRC"
[ "$(shasum "$T/s2/.git/index" | cut -d' ' -f1)" = "$idx_before" ] && ok "SRC index untouched" || no "SRC index changed"

echo "── C3: a missing path is refused ──"
seat s3; tip=$(git -C "$MAIL_ORIGIN" rev-parse main)
out=$(PIPER_REPO="$T/s3" bash "$V3" "mail(t): C3" mailboxes/cxo/inbox/taken.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && echo "$out" | grep -q "only adds mail" && ok "refused" || no "not refused (rc $rc)"
[ "$(git -C "$MAIL_ORIGIN" rev-parse main)" = "$tip" ] && ok "MAIL origin unchanged" || no "MAIL origin moved"

echo "── C4: a path already on MAIL with other content is refused ──"
seat s4; tip=$(git -C "$MAIL_ORIGIN" rev-parse main)
printf 'new\n' > "$T/s4/mailboxes/cxo/inbox/taken.md"
out=$(PIPER_REPO="$T/s4" bash "$V3" "mail(t): C4" mailboxes/cxo/inbox/taken.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && echo "$out" | grep -q "already has a different file" && ok "refused" || no "not refused (rc $rc)"
[ "$(git -C "$MAIL_ORIGIN" rev-parse main)" = "$tip" ] && ok "MAIL origin unchanged" || no "MAIL origin moved"
[ -e "$T/s4/mailboxes/cxo/inbox/taken.md" ] && ok "sender's copy kept on refusal" || no "sender's copy deleted on refusal"

echo "── C5: an SSH remote on the mail clone is refused ──"
git clone -q "$MAIL_ORIGIN" "$T/mailclone-ssh"; git -C "$T/mailclone-ssh" remote set-url origin git@example.invalid:x/y.git
seat s5; printf 'x\n' > "$T/s5/mailboxes/cxo/inbox/c5.md"
out=$(PIPER_MAILBOX_REPO="$T/mailclone-ssh" PIPER_REPO="$T/s5" bash "$V3" "mail(t): C5" mailboxes/cxo/inbox/c5.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && echo "$out" | grep -q "remote is SSH" && ok "refused" || no "not refused (rc $rc)"

echo "── C6: a missing clone stops loudly; nothing reaches SRC ──"
seat s6; before=$(src_tip); printf 'x\n' > "$T/s6/mailboxes/cxo/inbox/c6.md"
out=$(PIPER_MAILBOX_REPO="$T/no-such-clone" PIPER_REPO="$T/s6" bash "$V3" "mail(t): C6" mailboxes/cxo/inbox/c6.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && echo "$out" | grep -q "nothing falls back" && ok "stopped loudly" || no "did not stop (rc $rc)"
[ "$(src_tip)" = "$before" ] && ok "SRC origin untouched" || no "SRC origin moved"

echo "── C7: MAIL_EDIT_EXISTING is refused in clone mode ──"
seat s7; printf 'x\n' > "$T/s7/mailboxes/cxo/inbox/c7.md"
out=$(MAIL_EDIT_EXISTING=why MAIL_EDIT_REVIEWED=r PIPER_REPO="$T/s7" bash "$V3" "mail(t): C7" mailboxes/cxo/inbox/c7.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && echo "$out" | grep -q "isn't available in clone mode" && ok "refused" || no "not refused (rc $rc)"

echo "── C8: the roster check runs on the snapshot, against MAIL (made-up names) ──"
seat s8
printf '{"tokens":["zq.vantwerp@zarqa.example"],"pairs":[],"context_first":[]}' > "$T/plain.json"
python3 "$SRC_SCRIPTS/roster_name_check.py" --build "$T/plain.json" --out "$T/hashes.json" >/dev/null
printf 'wrote to zq.vantwerp@zarqa.example today\n' > "$T/s8/mailboxes/cxo/inbox/c8.md"
out=$(PIPER_ROSTER_HASHES="$T/hashes.json" PIPER_REPO="$T/s8" bash "$V3" "mail(t): C8" mailboxes/cxo/inbox/c8.md 2>&1); rc=$?
[ "$rc" -ne 0 ] && ok "a listed name is refused" || no "listed name sent (rc $rc)"
! echo "$out" | grep -q "vantwerp" && ok "the word is not printed" || no "the word was printed"
printf 'nothing listed here\n' > "$T/s8/mailboxes/cxo/inbox/c8.md"
out=$(PIPER_ROSTER_HASHES="$T/hashes.json" PIPER_REPO="$T/s8" bash "$V3" "mail(t): C8 clean" mailboxes/cxo/inbox/c8.md 2>&1); rc=$?
[ "$rc" -eq 0 ] && on "$T/mailclone" mailboxes/cxo/inbox/c8.md && ok "a clean memo sends" || { no "clean memo not sent (rc $rc)"; echo "$out" | sed 's/^/      /'; }

echo "── C9: in-repo mode unchanged (no clone named) ──"
git clone -q "$MAIL_ORIGIN" "$T/s9"; mkdir -p "$T/s9/scripts"; cp "$T/s1/scripts/"*.py "$T/s1/scripts/"*.sh "$T/s9/scripts/"
printf 'in repo\n' > "$T/s9/mailboxes/cxo/inbox/c9.md"
out=$(env -u PIPER_MAILBOX_REPO PIPER_REPO="$T/s9" bash "$V3" "mail(t): C9" mailboxes/cxo/inbox/c9.md 2>&1); rc=$?
[ "$rc" -eq 0 ] && on "$T/s9" mailboxes/cxo/inbox/c9.md && ok "lands on the repo's own origin" || { no "in-repo send failed (rc $rc)"; echo "$out" | sed 's/^/      /'; }

echo "── C10: a memo changed after the read is kept, with a warning (Arch) ──"
seat s10
# session_trailers.sh runs after the snapshot and before the push: use it as the hook that edits the memo.
printf '#!/usr/bin/env bash\nprintf "edited later\\n" > "%s"\n' "$T/s10/mailboxes/cxo/inbox/c10.md" > "$T/s10/scripts/session_trailers.sh"
printf 'first\n' > "$T/s10/mailboxes/cxo/inbox/c10.md"
out=$(PIPER_REPO="$T/s10" bash "$V3" "mail(t): C10" mailboxes/cxo/inbox/c10.md 2>&1); rc=$?
[ "$rc" -eq 0 ] && on "$T/mailclone" mailboxes/cxo/inbox/c10.md && ok "sent" || { no "not sent (rc $rc)"; echo "$out" | sed 's/^/      /'; }
[ "$(git -C "$T/mailclone" show origin/main:mailboxes/cxo/inbox/c10.md)" = "first" ] && ok "the pushed copy is the snapshot" || no "pushed copy is not the snapshot"
[ "$(cat "$T/s10/mailboxes/cxo/inbox/c10.md" 2>/dev/null)" = "edited later" ] && ok "the changed file survives" || no "the changed file was deleted"
echo "$out" | grep -q "kept 'mailboxes/cxo/inbox/c10.md'" && ok "a warning names it" || no "no warning"

echo "── C11: a path with a '..' segment is refused; nothing sent, nothing deleted (HOST) ──"
seat s11; tip=$(git -C "$MAIL_ORIGIN" rev-parse main); printf 'keep\n' > "$T/s11/x.md"
out=$(PIPER_REPO="$T/s11" bash "$V3" "mail(t): C11" mailboxes/../x.md 2>&1); rc=$?
[ "$rc" -eq 2 ] && echo "$out" | grep -q "may not hold" && ok "refused" || no "not refused (rc $rc)"
[ "$(git -C "$MAIL_ORIGIN" rev-parse main)" = "$tip" ] && ok "MAIL origin unchanged" || no "MAIL origin moved"
[ -e "$T/s11/x.md" ] && ok "nothing deleted" || no "x.md deleted"

echo "════════ RESULT: $PASS passed, $FAIL failed ════════"
[ "$FAIL" -eq 0 ]
