#!/usr/bin/env bash
# test-mail-send.sh — isolated test harness for the push-to-ref mail bridge (#1259).
# Builds a throwaway origin + clones in a temp dir; never touches the real repo or real mail.
# Exercises: add, move (inbox→read), no-op, real parallel concurrency (rebuild-retry), and the
# cure (v3 works while the shared "main checkout" is diverged+dirty, and never touches it).
set -uo pipefail

V3="$(cd "$(dirname "$0")" && pwd)/mail-send.sh"
[ -f "$V3" ] || { echo "missing $V3"; exit 1; }
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=t@t
# The cases below send between seats that are on mail v4 now, which the v4-route check refuses since 11-23.
# This harness tests the v3 bridge's mechanics, so it takes the documented fallback for every send (CIO 12-09;
# 9 of 67 cases had been failing on that refusal alone).
export PIPER_V3_FALLBACK="test-mail-send.sh: v3 mechanics under test"
# Never read the real roster hash file here; T-roster builds its own from made-up names.
export PIPER_ROSTER_HASHES="${TMPDIR:-/tmp}/no-such-roster-hashes.json"
T="$(mktemp -d "${TMPDIR:-/tmp}/mailtest.XXXXXX")"
trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
onmain(){ git -C "$1" cat-file -e "origin/main:$2" 2>/dev/null; }   # path exists on origin/main?
gone(){ ! git -C "$1" cat-file -e "origin/main:$2" 2>/dev/null; }   # path absent on origin/main?

# ---- origin + seed ----
ORIGIN="$T/origin.git"; git init --bare -q -b main "$ORIGIN"
SEED="$T/seed"; git clone -q "$ORIGIN" "$SEED"
mkdir -p "$SEED"/mailboxes/{cio,cxo,lead}/inbox "$SEED"/mailboxes/lead/read
printf 'x\n' > "$SEED/mailboxes/lead/inbox/memo-existing.md"   # a pre-existing inbox memo (for the move test)
printf 'manifest\n' > "$SEED/mailboxes/lead/read/MANIFEST.md"
: > "$SEED/mailboxes/cio/inbox/.gitkeep"   # git doesn't track empty dirs → keep cio/cxo inboxes present in clones
: > "$SEED/mailboxes/cxo/inbox/.gitkeep"
git -C "$SEED" add -A; git -C "$SEED" commit -qm "seed"; git -C "$SEED" push -q origin HEAD:main
SRC_SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
# mail-send.sh runs the #1691 / #1845 / #1616 guards out of $REPO/scripts, so each clone needs them (untracked).
# v4_route_hint.py too (CIO 12-09): without it python exits 2, which mail-send.sh reads as the v4 refusal, so
# every send in this harness was refused from 11-23 (when the check became a refusal) until this line.
clone(){ git clone -q "$ORIGIN" "$T/$1"; mkdir -p "$T/$1/scripts"; cp "$SRC_SCRIPTS"/check_autoclose_keywords.py "$SRC_SCRIPTS"/mailbox_bearer_lint.py "$SRC_SCRIPTS"/secret_shapes.py "$SRC_SCRIPTS"/mailbox_filename_lint.py "$SRC_SCRIPTS"/stamp_check.py "$SRC_SCRIPTS"/draft_births.py "$SRC_SCRIPTS"/session_trailers.sh "$SRC_SCRIPTS"/v4_route_hint.py "$SRC_SCRIPTS"/roster_name_check.py "$SRC_SCRIPTS"/mailbox_root.py "$T/$1/scripts/"; }   # a fresh worktree-clone = one agent

echo "── T1: happy-path add (memo lands on origin/main) ──"
clone wtA
printf 'hello from A\n' > "$T/wtA/mailboxes/cxo/inbox/memo-a.md"
PIPER_REPO="$T/wtA" bash "$V3" "mail(a): T1" mailboxes/cxo/inbox/memo-a.md >/dev/null 2>&1
git -C "$T/wtA" fetch -q origin
onmain "$T/wtA" mailboxes/cxo/inbox/memo-a.md && ok "memo-a on origin/main" || no "memo-a NOT on origin/main"
[ "$(git -C "$T/wtA" show origin/main:mailboxes/cxo/inbox/memo-a.md)" = "hello from A" ] && ok "content correct" || no "content wrong"
[ "$(git -C "$T/wtA" log --oneline origin/main | wc -l | tr -d ' ')" = "2" ] && ok "linear history (seed+1)" || no "history not linear"

echo "── T2: move (inbox→read: read added + inbox removed, both halves) ──"
clone wtB
mv "$T/wtB/mailboxes/lead/inbox/memo-existing.md" "$T/wtB/mailboxes/lead/read/memo-existing.md"
PIPER_REPO="$T/wtB" bash "$V3" "mail(b): T2 triage move" \
    mailboxes/lead/read/memo-existing.md mailboxes/lead/inbox/memo-existing.md >/dev/null 2>&1
git -C "$T/wtB" fetch -q origin
onmain "$T/wtB" mailboxes/lead/read/memo-existing.md && ok "read/ copy on origin" || no "read/ copy missing"
gone   "$T/wtB" mailboxes/lead/inbox/memo-existing.md && ok "inbox/ copy removed on origin" || no "inbox/ copy NOT removed"

echo "── T3: no-op guard (paths already match origin → nothing sent, no new commit) ──"
clone wtC
before=$(git -C "$T/wtC" rev-parse origin/main)
# pass a path identical to origin (re-create memo-a with same content already on origin)
mkdir -p "$T/wtC/mailboxes/cxo/inbox"; printf 'hello from A\n' > "$T/wtC/mailboxes/cxo/inbox/memo-a.md"
out=$(PIPER_REPO="$T/wtC" bash "$V3" "mail(c): T3 noop" mailboxes/cxo/inbox/memo-a.md 2>&1)
git -C "$T/wtC" fetch -q origin
after=$(git -C "$T/wtC" rev-parse origin/main)
[ "$before" = "$after" ] && ok "no new commit on no-op" || no "no-op created a commit"
echo "$out" | grep -q "nothing to send" && ok "reported 'nothing changed'" || no "didn't report no-op"

echo "── T4: REAL concurrency — 5 parallel sends, all land, no lost updates ──"
git -C "$T/wtA" fetch -q origin; base4=$(git -C "$T/wtA" rev-parse origin/main)   # fresh tip right before the race
n=5; pids=()
for i in $(seq 1 $n); do
    clone "wtc$i"
    printf 'concurrent %s\n' "$i" > "$T/wtc$i/mailboxes/cio/inbox/memo-c$i.md"
    ( PIPER_REPO="$T/wtc$i" bash "$V3" "mail(c$i): T4 concurrent $i" mailboxes/cio/inbox/memo-c$i.md >/dev/null 2>&1 ) &
    pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
git -C "$T/wtA" fetch -q origin
landed=0
for i in $(seq 1 $n); do onmain "$T/wtA" "mailboxes/cio/inbox/memo-c$i.md" && landed=$((landed+1)); done
[ "$landed" = "$n" ] && ok "all $n concurrent memos landed (rebuild-retry held)" || no "only $landed/$n landed — LOST UPDATES"
# history must be linear (no merge commits, no losses): exactly +N over the pre-concurrency tip
depth_before=$(git -C "$T/wtA" rev-list --count "$base4")
depth_after=$(git -C "$T/wtA" rev-list --count origin/main)
[ "$((depth_after - depth_before))" = "$n" ] && ok "exactly +$n linear commits (no merges/losses)" || no "commit delta = $((depth_after-depth_before)), expected $n"

echo "── T5: THE CURE — v3 works while the 'main checkout' is diverged+dirty, and never touches it ──"
# Make SEED (the shared main checkout) diverged + dirty: a stranded local commit + uncommitted WIP + untracked junk.
printf 'stranded local commit\n' > "$SEED/mailboxes/cio/inbox/stranded.md"
git -C "$SEED" add -A; git -C "$SEED" commit -qm "stranded local (never pushed)" >/dev/null 2>&1
printf 'dirty wip\n' >> "$SEED/mailboxes/lead/read/MANIFEST.md"     # uncommitted modification
printf 'junk\n' > "$SEED/mailboxes/cio/inbox/untracked-junk.md"     # untracked residue
seed_head_before=$(git -C "$SEED" rev-parse HEAD)
seed_status_before=$(git -C "$SEED" status --porcelain | sort)
# Now an agent (wtD) sends mail via v3 — should SUCCEED despite SEED's mess, and leave SEED untouched.
clone wtD
printf 'sent despite the mess\n' > "$T/wtD/mailboxes/cxo/inbox/memo-d.md"
PIPER_REPO="$T/wtD" bash "$V3" "mail(d): T5 sent while main checkout is a mess" mailboxes/cxo/inbox/memo-d.md >/dev/null 2>&1
rc=$?
git -C "$T/wtD" fetch -q origin
[ "$rc" = 0 ] && onmain "$T/wtD" mailboxes/cxo/inbox/memo-d.md && ok "send SUCCEEDED despite diverged+dirty main checkout" || no "send failed/missing"
seed_head_after=$(git -C "$SEED" rev-parse HEAD)
seed_status_after=$(git -C "$SEED" status --porcelain | sort)
[ "$seed_head_before" = "$seed_head_after" ] && ok "main checkout's local HEAD untouched" || no "main checkout HEAD moved"
[ "$seed_status_before" = "$seed_status_after" ] && ok "main checkout's dirty WIP untouched (nothing swept/stranded)" || no "main checkout WIP changed"

echo "── T6: #1310 self-reconcile — no residue left on the sender's worktree, later merge is clean ──"
# Realistic worktree: a feature branch with the agent's own commit ahead of main (so a plain
# reset-to-main can't apply — the reconcile must be path-scoped, not a branch reset).
clone wtE
git -C "$T/wtE" checkout -q -b claude/wtE-cycle
printf 'agent session-log work\n' > "$T/wtE/dev-note.txt"
git -C "$T/wtE" add dev-note.txt; git -C "$T/wtE" commit -qm "agent's own commit ahead of main" >/dev/null 2>&1
# Pre-seed a movable memo onto origin/main (clean ADD), then FF the feature branch to include it.
printf 'movable\n' > "$T/wtE/mailboxes/cxo/inbox/memo-move-e.md"
PIPER_REPO="$T/wtE" bash "$V3" "mail(e): T6 pre-seed movable" mailboxes/cxo/inbox/memo-move-e.md >/dev/null 2>&1
git -C "$T/wtE" fetch -q origin
git -C "$T/wtE" merge -q origin/main --no-edit >/dev/null 2>&1 || no "T6 pre-seed merge failed (harness bug)"
# The reconcile scenario: a NEW memo (untracked ADD) + a MOVE of the seeded memo (tracked delete +
# untracked ADD), all sent in one shot.
printf 'reconcile test\n' > "$T/wtE/mailboxes/cxo/inbox/memo-e.md"
mv "$T/wtE/mailboxes/cxo/inbox/memo-move-e.md" "$T/wtE/mailboxes/lead/read/memo-move-e.md"
PIPER_REPO="$T/wtE" bash "$V3" "mail(e): T6 reconcile" \
    mailboxes/cxo/inbox/memo-e.md \
    mailboxes/lead/read/memo-move-e.md \
    mailboxes/cxo/inbox/memo-move-e.md >/dev/null 2>&1
residue=$(git -C "$T/wtE" status --porcelain -- mailboxes)
[ -z "$residue" ] && ok "no mailbox residue left on worktree after send" || no "residue remains: $residue"
if git -C "$T/wtE" merge -q origin/main --no-edit >/dev/null 2>&1; then ok "later 'git merge origin/main' is collision-free"; else no "merge collided (residue not reconciled)"; fi
onmain "$T/wtE" mailboxes/cxo/inbox/memo-e.md && ok "the new memo still landed on origin/main" || no "new memo missing on origin"
gone   "$T/wtE" mailboxes/cxo/inbox/memo-move-e.md && ok "the move's inbox half removed on origin/main" || no "move inbox-half not removed"

echo "── T7: #1296 — NOTE flags an unpassed dirty mailbox path, but never touches it ──"
# Simulate the real-world gap: a MANIFEST regen written during the mail-loop but forgotten
# from the mail-send call (own-MANIFEST case, not the recipient's — recipient MANIFESTs are
# never sender-touched per convention).
clone wtF
printf 'sent normally\n' > "$T/wtF/mailboxes/cxo/inbox/memo-f.md"
mkdir -p "$T/wtF/mailboxes/cio/inbox"
printf 'regenerated manifest, forgotten from the send\n' > "$T/wtF/mailboxes/cio/inbox/MANIFEST.md"
out=$(PIPER_REPO="$T/wtF" bash "$V3" "mail(f): T7 forgot my own manifest regen" mailboxes/cxo/inbox/memo-f.md 2>&1)
git -C "$T/wtF" fetch -q origin
onmain "$T/wtF" mailboxes/cxo/inbox/memo-f.md && ok "the passed memo still landed" || no "the passed memo missing"
echo "$out" | grep -q "mailboxes/cio/inbox/MANIFEST.md" && ok "NOTE named the unpassed dirty path" || no "NOTE did not name the unpassed path"
echo "$out" | tail -1 | grep -q "left behind" && ok "alarm survives truncation to the last line (Lead 2026-08-26 fix)" || no "last line is not the alarm — truncation-safety regressed"
[ -f "$T/wtF/mailboxes/cio/inbox/MANIFEST.md" ] && [ "$(cat "$T/wtF/mailboxes/cio/inbox/MANIFEST.md")" = "regenerated manifest, forgotten from the send" ] \
    && ok "unpassed path left untouched on disk (detection only, no mutation)" || no "unpassed path was mutated — should never happen"
onmain "$T/wtF" mailboxes/cio/inbox/MANIFEST.md && no "unpassed path leaked onto origin/main — should never happen" || ok "unpassed path correctly absent from origin/main"

echo "── T8: hardened warn-path — a reconcile failure names the specific path ──"
# Force the checkout-half of reconcile to fail for exactly one path by making its directory
# unwritable, while a sibling path in the same send reconciles normally.
clone wtG
mkdir -p "$T/wtG/mailboxes/lead/read"
printf 'existing\n' > "$T/wtG/mailboxes/lead/read/memo-existing-g.md"
git -C "$T/wtG" add mailboxes/lead/read/memo-existing-g.md
git -C "$T/wtG" commit -qm "seed a tracked file for T8" >/dev/null 2>&1
git -C "$T/wtG" push -q origin HEAD:main
printf 'ok path\n' > "$T/wtG/mailboxes/cxo/inbox/memo-g-ok.md"
printf 'modified, checkout will be blocked\n' > "$T/wtG/mailboxes/lead/read/memo-existing-g.md"
chmod 000 "$T/wtG/mailboxes/lead/read"
out=$(PIPER_REPO="$T/wtG" bash "$V3" "mail(g): T8 one path blocked" \
    mailboxes/cxo/inbox/memo-g-ok.md mailboxes/lead/read/memo-existing-g.md 2>&1)
chmod 755 "$T/wtG/mailboxes/lead/read"
git -C "$T/wtG" fetch -q origin
onmain "$T/wtG" mailboxes/cxo/inbox/memo-g-ok.md && ok "the send itself still succeeded" || no "the send failed — should have succeeded despite reconcile issue"
echo "$out" | grep -q "mailboxes/lead/read/memo-existing-g.md" && ok "warning named the specific blocked path" || no "warning did not name the blocked path"

echo "── T9: Lead's 08-26 guard — half-pushed inbox->read move warns loudly ──"
# The exact incident: a read/ copy is pushed while its inbox/ sibling is left on origin/main,
# not part of this send. Seed a real inbox/ original, then push only its read/ sibling.
clone wtH
mkdir -p "$T/wtH/mailboxes/lead/inbox"
printf 'original, staying on main\n' > "$T/wtH/mailboxes/lead/inbox/memo-h.md"
git -C "$T/wtH" add mailboxes/lead/inbox/memo-h.md
git -C "$T/wtH" commit -qm "seed the stranded inbox original for T9" >/dev/null 2>&1
git -C "$T/wtH" push -q origin HEAD:main
mkdir -p "$T/wtH/mailboxes/lead/read"
printf 'original, staying on main\n' > "$T/wtH/mailboxes/lead/read/memo-h.md"   # read/ half only — inbox/ half NOT passed
out=$(PIPER_REPO="$T/wtH" bash "$V3" "mail(h): T9 half-pushed move" mailboxes/lead/read/memo-h.md 2>&1)
git -C "$T/wtH" fetch -q origin
onmain "$T/wtH" mailboxes/lead/read/memo-h.md && ok "the read/ half still landed" || no "the read/ half missing"
onmain "$T/wtH" mailboxes/lead/inbox/memo-h.md && ok "inbox/ half correctly still stranded on origin/main (reproduces the incident)" || no "inbox/ half unexpectedly gone"
echo "$out" | grep -q "mailboxes/lead/inbox/memo-h.md is STILL on" && ok "WARNING named the stranded inbox/ sibling" || no "warning did not fire for the stranded sibling"
echo "$out" | grep -q "pass both paths" && ok "warning told the caller what to do" || no "warning missing the fix instruction"
echo "$out" | tail -1 | grep -q "STRANDED" && ok "alarm survives truncation to the last line (Lead 2026-08-26 fix)" || no "last line is not the alarm — truncation-safety regressed"

echo "── T10: Lead's 08-26 guard — passing both halves together produces no warning ──"
clone wtI
mkdir -p "$T/wtI/mailboxes/lead/inbox"
printf 'original\n' > "$T/wtI/mailboxes/lead/inbox/memo-i.md"
git -C "$T/wtI" add mailboxes/lead/inbox/memo-i.md
git -C "$T/wtI" commit -qm "seed the inbox original for T10" >/dev/null 2>&1
git -C "$T/wtI" push -q origin HEAD:main
mkdir -p "$T/wtI/mailboxes/lead/read"
printf 'original\n' > "$T/wtI/mailboxes/lead/read/memo-i.md"
rm -f "$T/wtI/mailboxes/lead/inbox/memo-i.md"   # both halves of the move, both passed below
out=$(PIPER_REPO="$T/wtI" bash "$V3" "mail(i): T10 complete move" \
    mailboxes/lead/read/memo-i.md mailboxes/lead/inbox/memo-i.md 2>&1)
git -C "$T/wtI" fetch -q origin
onmain "$T/wtI" mailboxes/lead/read/memo-i.md && ok "the read/ half landed" || no "the read/ half missing"
gone   "$T/wtI" mailboxes/lead/inbox/memo-i.md && ok "the inbox/ half correctly removed" || no "the inbox/ half not removed"
echo "$out" | grep -q "is STILL on" && no "false-positive warning fired on a complete move" || ok "no warning on a correctly-complete move"

echo "── T11: Docs's 08-26 false-positive — inbox/ path passed but content unchanged (no tree delta) ──"
# Docs's exact shape: both read/ and inbox/ MANIFEST paths are passed, but inbox/MANIFEST.md's
# local content already matches what's on origin/main, so write-tree produces no delta for that
# path — the tree looks identical to "never touched" even though the caller explicitly named it.
clone wtJ
mkdir -p "$T/wtJ/mailboxes/docs/inbox" "$T/wtJ/mailboxes/docs/read"
printf 'manifest content\n' > "$T/wtJ/mailboxes/docs/inbox/MANIFEST.md"
git -C "$T/wtJ" add mailboxes/docs/inbox/MANIFEST.md
git -C "$T/wtJ" commit -qm "seed docs MANIFEST for T11" >/dev/null 2>&1
git -C "$T/wtJ" push -q origin HEAD:main
printf 'triage source memo\n' > "$T/wtJ/mailboxes/docs/inbox/memo-j.md"
mv "$T/wtJ/mailboxes/docs/inbox/memo-j.md" "$T/wtJ/mailboxes/docs/read/memo-j.md"
printf 'manifest content\n' > "$T/wtJ/mailboxes/docs/inbox/MANIFEST.md"   # re-write, SAME content as origin
out=$(PIPER_REPO="$T/wtJ" bash "$V3" "mail(j): T11 manifest already matches origin" \
    mailboxes/docs/read/memo-j.md mailboxes/docs/inbox/MANIFEST.md 2>&1)
git -C "$T/wtJ" fetch -q origin
onmain "$T/wtJ" mailboxes/docs/read/memo-j.md && ok "the read/ memo landed" || no "the read/ memo missing"
echo "$out" | grep -q "STRANDED" && no "false positive: warned even though inbox/MANIFEST.md was explicitly passed" || ok "no false-positive warning when the sibling path was explicitly passed, even with no tree delta"

echo "── T12: #1716 — cc: recipient named in frontmatter but not delivered triggers a warning ──"
# Reproduces the HOST/Arch shape: a memo's YAML frontmatter names `cio, cxo` in cc:, but the
# caller only passes the `to:` recipient's inbox path (plus the sender's own sent/ mirror,
# per cohort convention) — the cc'd recipients' inbox copies never made it into the argument
# list, so their inbox never gets the file. The check only scans sent/ paths (see mail-send.sh's
# #1716 comment) — an inbox/read-only call is a triage move, not a send, and must NOT trigger it.
clone wtK
mkdir -p "$T/wtK/mailboxes/lead/inbox" "$T/wtK/mailboxes/exec/sent"
cat > "$T/wtK/mailboxes/lead/inbox/memo-k.md" <<'EOF'
---
from: exec
to: lead
cc: cio, cxo
subject: "test"
date: 2026-09-01
---

body
EOF
cp "$T/wtK/mailboxes/lead/inbox/memo-k.md" "$T/wtK/mailboxes/exec/sent/memo-k.md"
out=$(PIPER_REPO="$T/wtK" bash "$V3" "mail(k): T12 cc gap" \
    mailboxes/lead/inbox/memo-k.md mailboxes/exec/sent/memo-k.md 2>&1)
git -C "$T/wtK" fetch -q origin
onmain "$T/wtK" mailboxes/lead/inbox/memo-k.md && ok "the passed memo still landed" || no "the passed memo missing"
echo "$out" | grep -q "names 'cio'.*wasn't part of this send" && ok "WARNING fired for missing cio delivery" || no "no warning for missing cio delivery"
echo "$out" | grep -q "names 'cxo'.*wasn't part of this send" && ok "WARNING fired for missing cxo delivery" || no "no warning for missing cxo delivery"

echo "── T13: #1716 — no false-positive when every named recipient's inbox copy is passed ──"
clone wtL
mkdir -p "$T/wtL/mailboxes/lead/inbox" "$T/wtL/mailboxes/cio/inbox" "$T/wtL/mailboxes/exec/sent"
cat > "$T/wtL/mailboxes/lead/inbox/memo-l.md" <<'EOF'
---
from: exec
to: lead
cc: cio
subject: "test"
date: 2026-09-01
---

body
EOF
cp "$T/wtL/mailboxes/lead/inbox/memo-l.md" "$T/wtL/mailboxes/cio/inbox/memo-l.md"
cp "$T/wtL/mailboxes/lead/inbox/memo-l.md" "$T/wtL/mailboxes/exec/sent/memo-l.md"
out=$(PIPER_REPO="$T/wtL" bash "$V3" "mail(l): T13 fully delivered" \
    mailboxes/lead/inbox/memo-l.md mailboxes/cio/inbox/memo-l.md mailboxes/exec/sent/memo-l.md 2>&1)
git -C "$T/wtL" fetch -q origin
onmain "$T/wtL" mailboxes/lead/inbox/memo-l.md && onmain "$T/wtL" mailboxes/cio/inbox/memo-l.md \
    && ok "both copies landed" || no "a copy is missing"
echo "$out" | grep -q "wasn't part of this send" && no "false-positive warning fired even though cio's inbox copy was passed" || ok "no false-positive when all named recipients are covered"

echo "── T14: #1716 — a plain inbox→read triage move never triggers the check (no sent/ path) ──"
# The false-positive this fix specifically guards against: archiving mail you already received
# (no sent/ mirror in this call, because you're not the sender) must produce zero #1716 warnings,
# even though the memo's own frontmatter still names cc's that obviously aren't part of this call.
clone wtM
mkdir -p "$T/wtM/mailboxes/cio/inbox" "$T/wtM/mailboxes/cio/read"
cat > "$T/wtM/mailboxes/cio/inbox/memo-m.md" <<'EOF'
---
from: exec
to: cio
cc: host, cxo
subject: "test"
date: 2026-09-01
---

body
EOF
git -C "$T/wtM" add mailboxes/cio/inbox/memo-m.md
git -C "$T/wtM" commit -qm "seed the inbox original for T14" >/dev/null 2>&1
git -C "$T/wtM" push -q origin HEAD:main
mv "$T/wtM/mailboxes/cio/inbox/memo-m.md" "$T/wtM/mailboxes/cio/read/memo-m.md"
out=$(PIPER_REPO="$T/wtM" bash "$V3" "mail(m): T14 pure triage move, not a send" \
    mailboxes/cio/read/memo-m.md mailboxes/cio/inbox/memo-m.md 2>&1)
git -C "$T/wtM" fetch -q origin
onmain "$T/wtM" mailboxes/cio/read/memo-m.md && ok "the read/ copy landed" || no "the read/ copy missing"
echo "$out" | grep -q "#1716" && no "false-positive: #1716 warning fired on a pure triage move" || ok "no #1716 warning on a pure inbox->read triage move"

echo "── T15: #7m — filename date disagreeing with its own frontmatter date: triggers a warning ──"
# Reproduces CIO's real Ship #059 incident: filename carries a stale date, frontmatter has the
# real one.
clone wtN
mkdir -p "$T/wtN/mailboxes/exec/inbox"
cat > "$T/wtN/mailboxes/exec/inbox/workstream-059-cio-2026-08-28.md" <<'EOF'
---
from: cio
to: exec
subject: "test"
date: 2026-09-04
---

body
EOF
out=$(PIPER_REPO="$T/wtN" bash "$V3" "mail(n): T15 stale filename date" \
    mailboxes/exec/inbox/workstream-059-cio-2026-08-28.md 2>&1)
git -C "$T/wtN" fetch -q origin
onmain "$T/wtN" mailboxes/exec/inbox/workstream-059-cio-2026-08-28.md && ok "the passed memo still landed despite the mismatch" || no "the passed memo missing"
echo "$out" | grep -q "filename says 2026-08-28 but its own frontmatter date: says 2026-09-04" && ok "WARNING fired naming both dates (#7m)" || no "expected the #7m mismatch warning, got: $(echo "$out" | grep '#7m')"

echo "── T16: #7m — no false-positive when the filename date matches frontmatter date: ──"
clone wtO
mkdir -p "$T/wtO/mailboxes/exec/inbox"
cat > "$T/wtO/mailboxes/exec/inbox/workstream-060-cio-2026-09-05.md" <<'EOF'
---
from: cio
to: exec
subject: "test"
date: 2026-09-05
---

body
EOF
out=$(PIPER_REPO="$T/wtO" bash "$V3" "mail(o): T16 matching filename date" \
    mailboxes/exec/inbox/workstream-060-cio-2026-09-05.md 2>&1)
git -C "$T/wtO" fetch -q origin
onmain "$T/wtO" mailboxes/exec/inbox/workstream-060-cio-2026-09-05.md && ok "the memo landed" || no "the memo missing"
echo "$out" | grep -q "#7m" && no "false-positive: #7m warning fired on a matching filename/frontmatter date" || ok "no #7m warning when the dates agree"

echo "── T17: #7m — silent when the filename has no date segment at all ──"
clone wtP
mkdir -p "$T/wtP/mailboxes/exec/inbox"
cat > "$T/wtP/mailboxes/exec/inbox/note-no-date-in-name.md" <<'EOF'
---
from: cio
to: exec
subject: "test"
date: 2026-09-05
---

body
EOF
out=$(PIPER_REPO="$T/wtP" bash "$V3" "mail(p): T17 no filename date" \
    mailboxes/exec/inbox/note-no-date-in-name.md 2>&1)
echo "$out" | grep -q "#7m" && no "false-positive: #7m warning fired on a filename with no date segment" || ok "no #7m warning when the filename carries no date at all"

echo "── T18: #7m — silent when the file has no frontmatter date: field ──"
clone wtQ
mkdir -p "$T/wtQ/mailboxes/exec/inbox"
cat > "$T/wtQ/mailboxes/exec/inbox/note-2026-09-05-no-frontmatter-date.md" <<'EOF'
**From**: CIO
**To**: Exec
**Subject**: test, bold-header style with no date: key
EOF
out=$(PIPER_REPO="$T/wtQ" bash "$V3" "mail(q): T18 no frontmatter date field" \
    mailboxes/exec/inbox/note-2026-09-05-no-frontmatter-date.md 2>&1)
echo "$out" | grep -q "#7m" && no "false-positive: #7m warning fired on a file with no frontmatter date: field" || ok "no #7m warning when the file has no frontmatter date: field"

echo "── T19: reply-to advisory — sent/ mirror lacking reply-to: warns but still delivers ──"
clone wtR
mkdir -p "$T/wtR/mailboxes/lead/inbox" "$T/wtR/mailboxes/exec/sent"
cat > "$T/wtR/mailboxes/lead/inbox/memo-r.md" <<'EOF2'
---
from: exec
to: lead
subject: "test"
date: 2026-10-08
---

body
EOF2
cp "$T/wtR/mailboxes/lead/inbox/memo-r.md" "$T/wtR/mailboxes/exec/sent/memo-r.md"
out=$(PIPER_REPO="$T/wtR" bash "$V3" "mail(r): T19 no reply-to" \
    mailboxes/lead/inbox/memo-r.md mailboxes/exec/sent/memo-r.md 2>&1)
git -C "$T/wtR" fetch -q origin
onmain "$T/wtR" mailboxes/lead/inbox/memo-r.md && ok "advisory did not block delivery" || no "memo blocked by the advisory"
echo "$out" | grep -q "memo-r.md' has no reply-to:" && ok "WARNING fired for missing reply-to" || no "no reply-to warning"

echo "── T20: reply-to advisory — silent when reply-to: is present, and on a triage move ──"
clone wtS
mkdir -p "$T/wtS/mailboxes/lead/inbox" "$T/wtS/mailboxes/exec/sent"
cat > "$T/wtS/mailboxes/lead/inbox/memo-s.md" <<'EOF2'
---
from: exec
to: lead
reply-to: piper-morgan-product:mailboxes/exec/inbox/
subject: "test"
date: 2026-10-08
---

body
EOF2
cp "$T/wtS/mailboxes/lead/inbox/memo-s.md" "$T/wtS/mailboxes/exec/sent/memo-s.md"
out=$(PIPER_REPO="$T/wtS" bash "$V3" "mail(s): T20 with reply-to" \
    mailboxes/lead/inbox/memo-s.md mailboxes/exec/sent/memo-s.md 2>&1)
echo "$out" | grep -q "no reply-to:" && no "false-positive: warned though reply-to: present" || ok "silent when reply-to: present"
clone wtT
mkdir -p "$T/wtT/mailboxes/cxo/read"
mv "$T/wtT/mailboxes/cxo/inbox/memo-a.md" "$T/wtT/mailboxes/cxo/read/memo-a.md"
out=$(PIPER_REPO="$T/wtT" bash "$V3" "mail(t): T20 triage move" \
    mailboxes/cxo/read/memo-a.md mailboxes/cxo/inbox/memo-a.md 2>&1)
echo "$out" | grep -q "no reply-to:" && no "false-positive on a triage move" || ok "silent on an inbox->read triage move"

echo "── T21: R4(a) — a NEW file in the retired xian (ceo) inbox is refused; edits and moves of old files pass ──"
clone wtU
mkdir -p "$T/wtU/mailboxes/xian (ceo)/inbox" "$T/wtU/mailboxes/xian (ceo)/read"
printf 'old memo\n' > "$T/wtU/mailboxes/xian (ceo)/inbox/memo-old.md"
printf 'old memo 2\n' > "$T/wtU/mailboxes/xian (ceo)/inbox/memo-old2.md"
git -C "$T/wtU" add -A; git -C "$T/wtU" commit -qm "seed retired box"; git -C "$T/wtU" push -q origin HEAD:main
git -C "$T/wtU" fetch -q origin
before=$(git -C "$T/wtU" rev-parse origin/main)
printf 'new memo\n' > "$T/wtU/mailboxes/xian (ceo)/inbox/memo-new.md"
out=$(PIPER_REPO="$T/wtU" bash "$V3" "mail(u): T21 new to retired box" "mailboxes/xian (ceo)/inbox/memo-new.md" 2>&1); rc=$?
git -C "$T/wtU" fetch -q origin
[ "$rc" = 2 ] && [ "$(git -C "$T/wtU" rev-parse origin/main)" = "$before" ] && ok "new file refused (rc 2, nothing pushed)" || no "new file NOT refused (rc $rc)"
echo "$out" | grep -q "send it to exec" && ok "refusal points at exec" || no "refusal lacks the exec pointer"
rm -f "$T/wtU/mailboxes/xian (ceo)/inbox/memo-new.md"
printf 'old memo, edited\n' > "$T/wtU/mailboxes/xian (ceo)/inbox/memo-old.md"
PIPER_REPO="$T/wtU" bash "$V3" "mail(u): T21 edit old" "mailboxes/xian (ceo)/inbox/memo-old.md" >/dev/null 2>&1
git -C "$T/wtU" fetch -q origin
[ "$(git -C "$T/wtU" show "origin/main:mailboxes/xian (ceo)/inbox/memo-old.md")" = "old memo, edited" ] && ok "edit of an existing file passes" || no "edit of an existing file blocked"
mv "$T/wtU/mailboxes/xian (ceo)/inbox/memo-old2.md" "$T/wtU/mailboxes/xian (ceo)/read/memo-old2.md"
PIPER_REPO="$T/wtU" bash "$V3" "mail(u): T21 move old" "mailboxes/xian (ceo)/read/memo-old2.md" "mailboxes/xian (ceo)/inbox/memo-old2.md" >/dev/null 2>&1
git -C "$T/wtU" fetch -q origin
gone "$T/wtU" "mailboxes/xian (ceo)/inbox/memo-old2.md" && onmain "$T/wtU" "mailboxes/xian (ceo)/read/memo-old2.md" && ok "inbox->read move of an old file passes" || no "move of an old file blocked"

echo ""
echo "── T-draft-age (10-19): a memo first written 2h ago warns at send, and the warning repeats last ──"
clone wtDA
printf 'board line, drafted early\n' > "$T/wtDA/mailboxes/cxo/inbox/memo-da.md"
mkdir -p "$T/wtDA/dev/state"
printf 'mailboxes/cxo/inbox/memo-da.md\t%s\n' "$(( $(date +%s) - 7200 ))" > "$T/wtDA/dev/state/draft-births.tsv"
DA_OUT=$(PIPER_REPO="$T/wtDA" bash "$V3" "mail(da): draft age" mailboxes/cxo/inbox/memo-da.md 2>&1)
git -C "$T/wtDA" fetch -q origin
onmain "$T/wtDA" mailboxes/cxo/inbox/memo-da.md && ok "stale draft still sends (advisory)" || no "stale draft NOT sent"
printf '%s' "$DA_OUT" | grep -q "draft-age WARN: mailboxes/cxo/inbox/memo-da.md was first written" && ok "draft-age WARN printed" || no "no draft-age WARN"

echo ""
echo "── T-stamp-now (10-30): 'date: now' becomes one clock reading in every copy; a stamp ahead is refused; the commit carries derived trailers ──"
clone wtSN
printf -- '---\nfrom: cio\ndate: now\n---\nbody\n' > "$T/wtSN/mailboxes/cxo/inbox/memo-sn.md"
cp "$T/wtSN/mailboxes/cxo/inbox/memo-sn.md" "$T/wtSN/mailboxes/lead/inbox/memo-sn.md"
CLAUDE_CODE_BRIDGE_SESSION_ID=session_TEST PIPER_REPO="$T/wtSN" bash "$V3" "mail(sn): now" mailboxes/cxo/inbox/memo-sn.md mailboxes/lead/inbox/memo-sn.md >/dev/null 2>&1
git -C "$T/wtSN" fetch -q origin
SN_A=$(git -C "$T/wtSN" show origin/main:mailboxes/cxo/inbox/memo-sn.md 2>/dev/null | sed -n 's/^date: //p')
SN_B=$(git -C "$T/wtSN" show origin/main:mailboxes/lead/inbox/memo-sn.md 2>/dev/null | sed -n 's/^date: //p')
printf '%s' "$SN_A" | grep -qE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} PT$' && [ "$SN_A" = "$SN_B" ] && ok "date: now stamped, same in both copies ($SN_A)" || no "date: now not stamped alike ('$SN_A' / '$SN_B')"
git -C "$T/wtSN" log -1 --format=%B origin/main | grep -q "^Claude-Session: https://claude.ai/code/session_TEST$" && ok "commit carries the derived Claude-Session trailer" || no "no Claude-Session trailer"
AHEAD1=$(TZ=America/Los_Angeles date -v+2M '+%Y-%m-%d %H:%M')
printf -- '---\nfrom: cio\ndate: %s PT\n---\nbody\n' "$AHEAD1" > "$T/wtSN/mailboxes/cxo/inbox/memo-ahead.md"
PIPER_REPO="$T/wtSN" bash "$V3" "mail(sn): ahead" mailboxes/cxo/inbox/memo-ahead.md >/dev/null 2>&1; SN_RC=$?
git -C "$T/wtSN" fetch -q origin
[ "$SN_RC" -ne 0 ] && ! onmain "$T/wtSN" mailboxes/cxo/inbox/memo-ahead.md && ok "a stamp 2 min ahead is refused" || no "a stamp 2 min ahead was sent (rc $SN_RC)"
[ "$(printf '%s\n' "$DA_OUT" | tail -1 | grep -c 'first written over an hour ago')" = "1" ] && ok "summary is the last line (survives | tail -1)" || no "summary not last"
[ ! -s "$T/wtDA/dev/state/draft-births.tsv" ] && ok "ledger row dropped after send" || no "ledger row kept"

echo ""
echo "── T-auth (10-31): an auth refusal is named as auth on the first attempt, not 'contention' after 6 ──"
clone wtAU
printf '#!/bin/sh\necho "Invalid username or token. Password authentication is not supported." >&2\nexit 1\n' > "$ORIGIN/hooks/pre-receive"; chmod +x "$ORIGIN/hooks/pre-receive"
printf 'auth\n' > "$T/wtAU/mailboxes/cxo/inbox/memo-au.md"
AU_OUT=$(PIPER_REPO="$T/wtAU" bash "$V3" "mail(au): auth" mailboxes/cxo/inbox/memo-au.md 2>&1); AU_RC=$?
rm -f "$ORIGIN/hooks/pre-receive"
[ "$AU_RC" -ne 0 ] && printf '%s' "$AU_OUT" | grep -q "refused by AUTHENTICATION" && ok "auth refusal named (rc $AU_RC)" || no "auth refusal not named (rc $AU_RC)"
printf '%s' "$AU_OUT" | grep -qE "persistent contention|attempt 2" && no "still retried or said contention" || ok "no retry, no 'contention'"

echo ""
echo "── T-edit (12-09): MAIL_EDIT_EXISTING edits files already on origin/main; new files still refused ──"
clone wtED
printf -- '---\nfrom: a\ndate: 2026-01-01 09:00 PT\n---\nold body\n' > "$T/wtED/mailboxes/cxo/inbox/memo-ed.md"
PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): seed old memo" mailboxes/cxo/inbox/memo-ed.md >/dev/null 2>&1
git -C "$T/wtED" fetch -q origin; git -C "$T/wtED" merge -q origin/main 2>/dev/null
printf -- '---\nfrom: a\ndate: 2099-01-01 09:00 PT\n---\nedited body\n' > "$T/wtED/mailboxes/cxo/inbox/memo-ed.md"
PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): plain edit" mailboxes/cxo/inbox/memo-ed.md >/dev/null 2>&1; ED_RC=$?
[ "$ED_RC" -ne 0 ] && ok "without the flag, a stamp ahead of the clock is refused (rc $ED_RC)" || no "plain edit with a future stamp went through"
ED_OUT=$(MAIL_EDIT_EXISTING="reviewed rename, test" MAIL_EDIT_REVIEWED="test pass" PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): edit existing" mailboxes/cxo/inbox/memo-ed.md 2>&1); ED_RC=$?
git -C "$T/wtED" fetch -q origin
[ "$ED_RC" = 0 ] && git -C "$T/wtED" show origin/main:mailboxes/cxo/inbox/memo-ed.md | grep -q "edited body" && ok "edit-existing lands the edit" || no "edit-existing did not land (rc $ED_RC): $ED_OUT"
printf '%s' "$ED_OUT" | grep -q "unbound variable" && no "edit mode hit an unbound variable: $ED_OUT" || ok "edit mode runs to the end (no unbound variable)"
git -C "$T/wtED" log -1 --format=%B origin/main | grep -q "Mail-Edit-Existing: reviewed rename, test" && ok "reason in the commit body" || no "reason missing from the commit body"
git -C "$T/wtED" log -1 --format=%B origin/main | grep -qE "Mail-Edit-Patch-Id: [0-9a-f]{40}" && ok "patch-id in the commit body" || no "patch-id missing from the commit body"
printf 'brand new\n' > "$T/wtED/mailboxes/cxo/inbox/memo-new-ed.md"
MAIL_EDIT_EXISTING="x" MAIL_EDIT_REVIEWED="y" PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): sneak a new file" mailboxes/cxo/inbox/memo-new-ed.md >/dev/null 2>&1; ED_RC=$?
git -C "$T/wtED" fetch -q origin
[ "$ED_RC" = 2 ] && gone "$T/wtED" mailboxes/cxo/inbox/memo-new-ed.md && ok "a new file is refused in edit mode (rc 2)" || no "new file not refused in edit mode (rc $ED_RC)"

printf -- '---\nfrom: a\ndate: 2099-01-01 09:00 PT\n---\nedited again\n' > "$T/wtED/mailboxes/cxo/inbox/memo-ed.md"
MAIL_EDIT_EXISTING="no reviewer" PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): no reviewer" mailboxes/cxo/inbox/memo-ed.md >/dev/null 2>&1; ED_RC=$?
[ "$ED_RC" = 2 ] && ok "edit mode without MAIL_EDIT_REVIEWED is refused (rc 2)" || no "edit mode without a reviewer not refused (rc $ED_RC)"
MAIL_EDIT_EXISTING="cap" MAIL_EDIT_REVIEWED="r" MAIL_EDIT_MAX=0 PIPER_REPO="$T/wtED" bash "$V3" "mail(ed): over cap" mailboxes/cxo/inbox/memo-ed.md >/dev/null 2>&1; ED_RC=$?
[ "$ED_RC" = 2 ] && ok "edit mode over the cap is refused (rc 2)" || no "edit mode over the cap not refused (rc $ED_RC)"
grep -q "reviewed=test pass" "$(git -C "$T/wtED" rev-parse --path-format=absolute --git-common-dir)/piper-mail-edit.log" && ok "edit use logged with its reviewer" || no "edit use not logged"
grep -qE "patch_id=[0-9a-f]{40} reviewed=test pass" "$(git -C "$T/wtED" rev-parse --path-format=absolute --git-common-dir)/piper-mail-edit.log" && ok "the log carries the patch-id" || no "patch-id missing from the log"

echo ""
echo "── T-roster (12-09): mail-send runs the roster check on what the passed files add (made-up names) ──"
clone wtRO
printf '{"tokens":["zq.vantwerp@zarqa.example"],"pairs":[],"context_first":[]}' > "$T/plain-ro.json"
python3 "$SRC_SCRIPTS/roster_name_check.py" --build "$T/plain-ro.json" --out "$T/hashes-ro.json" >/dev/null
printf 'wrote to zq.vantwerp@zarqa.example today\n' > "$T/wtRO/mailboxes/cxo/inbox/memo-ro.md"
RO_OUT=$(PIPER_ROSTER_HASHES="$T/hashes-ro.json" PIPER_REPO="$T/wtRO" bash "$V3" "mail(ro): names" mailboxes/cxo/inbox/memo-ro.md 2>&1); RO_RC=$?
git -C "$T/wtRO" fetch -q origin
[ "$RO_RC" = 1 ] && gone "$T/wtRO" mailboxes/cxo/inbox/memo-ro.md && ok "a memo naming a listed address is refused" || no "roster refusal missing (rc $RO_RC)"
printf '%s' "$RO_OUT" | grep -qi "vantwerp" && no "the refusal printed the word" || ok "the refusal does not print the word"
printf 'an alpha tester wrote today\n' > "$T/wtRO/mailboxes/cxo/inbox/memo-ro.md"
PIPER_ROSTER_HASHES="$T/hashes-ro.json" PIPER_REPO="$T/wtRO" bash "$V3" "mail(ro): clean" mailboxes/cxo/inbox/memo-ro.md >/dev/null 2>&1
git -C "$T/wtRO" fetch -q origin
onmain "$T/wtRO" mailboxes/cxo/inbox/memo-ro.md && ok "a clean memo sends" || no "clean memo did not send"

echo "════════ RESULT: $PASS passed, $FAIL failed ════════"
[ "$FAIL" = 0 ] && exit 0 || exit 1
