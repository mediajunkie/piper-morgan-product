#!/usr/bin/env bash
# test-duty-cycle-watchdog.sh — isolated test for the watchdog v2 nudge logic (dedup / cooldown /
# infra-collapse / recovery). Uses WATCHDOG_DRYRUN (fires no belts) + a fixture detector + temp log/state.
set -uo pipefail
W="$(cd "$(dirname "$0")" && pwd)/duty-cycle-watchdog.sh"
[ -f "$W" ] || { echo "missing $W"; exit 1; }
T="$(mktemp -d "${TMPDIR:-/tmp}/wdtest.XXXXXX")"; trap 'rm -rf "$T"' EXIT
LOG="$T/log"; STATE="$T/state"; FIX="$T/fixture"
PASS=0; FAIL=0
ok(){ echo "  ✅ $1"; PASS=$((PASS+1)); }
no(){ echo "  ❌ $1"; FAIL=$((FAIL+1)); }
run(){ # $1 = fixture freeze-output, $2 = cooldown (default 21600)
  printf '%s' "$1" > "$FIX"
  WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" \
    WATCHDOG_NUDGE_COOLDOWN="${2:-21600}" WATCHDOG_INFRA_THRESHOLD=3 \
    WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
}
lastlog(){ tail -1 "$LOG" 2>/dev/null; }

echo "── T1: cio newly stale → nudge (transition) ──"
run "STALE cio 9h (threshold 8h)
"
lastlog | grep -q "WOULD-NUDGE \[perrole\]: cio" && ok "nudged cio (perrole)" || no "didn't nudge cio → $(lastlog)"

echo "── T2: cio still stale, within cooldown → NO nudge (dedup) ──"
run "STALE cio 10h (threshold 8h)
"
lastlog | grep -q "no nudge" && ok "deduped within cooldown" || no "should dedup → $(lastlog)"

echo "── T3: cio still stale, cooldown=0 → re-nudge ──"
run "STALE cio 11h (threshold 8h)
" 0
lastlog | grep -q "WOULD-NUDGE" && ok "re-nudged after cooldown elapsed" || no "should re-nudge → $(lastlog)"

echo "── T4: 3 roles stale at once → infra-event framing ──"
: > "$STATE"
run "STALE cio 9h
STALE exec 7h
STALE ppm 8h
"
lastlog | grep -q "WOULD-NUDGE \[infra\]" && ok "infra-event framing (n_stale>=3)" || no "should be infra → $(lastlog)"

echo "── T5: all healthy → state cleared, no nudge ──"
run ""
[ ! -s "$STATE" ] && ok "state cleared when healthy" || no "state not cleared → $(cat "$STATE" 2>/dev/null)"

echo "── T6: recovered role drops from state; a new role nudges fresh ──"
: > "$STATE"; run "STALE cio 9h
" >/dev/null
run "STALE ppm 9h
"
lastlog | grep -q "WOULD-NUDGE \[perrole\]: ppm" && ok "new role (ppm) nudged" || no "ppm should nudge → $(lastlog)"
grep -q "^cio" "$STATE" 2>/dev/null && no "recovered cio still in state" || ok "recovered cio dropped from state"

echo "── T7: Belt 0 — DEFAULT OFF (disabled 6/28), but fires when explicitly enabled (=1) ──"
# T7a: default (no WATCHDOG_AUTO_FOREGROUND) → stale → NO foreground (the 6/28 disable)
: > "$LOG"; : > "$STATE"; run "STALE cio 9h
"
grep -q "WOULD-FOREGROUND" "$LOG" && no "Belt 0 fired by default — should be OFF since 6/28 → $(cat "$LOG")" || ok "Belt 0 OFF by default (disabled 6/28)"
# T7b: explicitly enabled (=1) → stale → foreground fires (mechanism preserved for single-window/Mac-Mini)
: > "$LOG"; : > "$STATE"; printf 'STALE cio 9h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_FOREGROUND=1 \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
grep -q "WOULD-FOREGROUND" "$LOG" && ok "Belt 0 still fires when explicitly enabled (=1)" || no "Belt 0 didn't fire when enabled → $(cat "$LOG")"

echo "── T8: WATCHDOG_AUTO_FOREGROUND=0 → Belt 0 suppressed (toggle) ──"
: > "$LOG"; : > "$STATE"; printf 'STALE cio 9h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_FOREGROUND=0 \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
grep -q "WOULD-FOREGROUND" "$LOG" && no "Belt 0 fired despite toggle off → $(cat "$LOG")" || ok "Belt 0 suppressed by toggle"

echo "── T9: Belt 4 — SPAWN_ROLES=cio, stale cio → WOULD-SPAWN (opt-in) ──"
: > "$LOG"; : > "$STATE"; run "STALE cio 9h
" 0
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_SPAWN_ROLES="cio" \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
grep -q "WOULD-SPAWN \[b4\]: cio" "$LOG" && ok "Belt 4 fires for opted-in role (cio)" || no "Belt 4 didn't fire → $(cat "$LOG")"

echo "── T10: Belt 4 — SPAWN_ROLES=cio, stale exec → NO spawn (not opted in) ──"
: > "$LOG"; : > "$STATE"; printf 'STALE exec 9h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_SPAWN_ROLES="cio" \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
grep -q "WOULD-SPAWN" "$LOG" && no "Belt 4 wrongly fired for non-opted-in role (exec) → $(cat "$LOG")" || ok "Belt 4 skipped non-opted-in role"

echo "── T11: Belt 4 — SPAWN_ROLES empty (default off) → no spawn ──"
: > "$LOG"; : > "$STATE"; run "STALE cio 9h
" 0
grep -q "WOULD-SPAWN" "$LOG" && no "Belt 4 fired despite empty SPAWN_ROLES → $(cat "$LOG")" || ok "Belt 4 off by default"

echo "── T12: Belt 4 — infra event (n_stale>=3) → no spawn even if opt-in ──"
: > "$LOG"; : > "$STATE"
printf 'STALE cio 9h\nSTALE exec 7h\nSTALE ppm 8h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_SPAWN_ROLES="cio exec ppm" \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" WATCHDOG_INFRA_THRESHOLD=3 bash "$W"
grep -q "WOULD-SPAWN" "$LOG" && no "Belt 4 fired on infra event — should skip → $(cat "$LOG")" || ok "Belt 4 skipped on infra event (n_stale>=3)"

echo "── T13: Belt 4 — docs case branch (added 2026-07-12) fires when opted in ──"
: > "$LOG"; : > "$STATE"; printf 'STALE docs 9h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_SPAWN_ROLES="docs" \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
grep -q "WOULD-SPAWN \[b4\]: docs" "$LOG" && ok "Belt 4 fires for the new docs case branch" || no "docs case branch didn't fire → $(cat "$LOG")"

echo "── T14: Belt 4 — a role with no case branch (ppm) still safely no-ops, doesn't crash ──"
: > "$LOG"; : > "$STATE"; printf 'STALE ppm 9h\n' > "$FIX"
WATCHDOG_DRYRUN=1 WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" WATCHDOG_AUTO_SPAWN_ROLES="ppm" \
  WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
rc=$?
[ "$rc" = 0 ] && ok "no-case-branch role exits cleanly (rc=0)" || no "non-zero exit for undefined role → rc=$rc"
grep -q "B4-SKIP: ppm (no spawn prompt defined" "$LOG" && ok "logs the skip reason for an undefined role" || no "missing skip-reason log → $(cat "$LOG")"

# T15-T17: Belt 2 on mail v4 (row 11l). The real (non-dry) path with every outside effect faked: a fake
# mail4 records its arguments and the body, a fake osascript records the desktop notice, HOME points at
# the temp dir so no Slack hook file is found.
F4="$T/fake-mail4"; FO="$T/fake-osascript"
cat > "$FO" <<'FAKE'
#!/usr/bin/env bash
echo shown >> "$WD_T/osascript.calls"
FAKE
make_mail4(){ # $1 = exit code
  cat > "$F4" <<FAKE
#!/usr/bin/env bash
printf '%s\n' "\$@" > "\$WD_T/mail4.args"
while [ \$# -gt 0 ]; do [ "\$1" = --body-file ] && cp "\$2" "\$WD_T/mail4.body"; shift; done
exit $1
FAKE
  chmod +x "$F4" "$FO"
}
real(){
  : > "$LOG"; : > "$STATE"; rm -f "$T/mail4.args" "$T/mail4.body" "$T/osascript.calls"
  printf 'STALE docs 9h (threshold 8h)\n' > "$FIX"
  WD_T="$T" HOME="$T" MAIL4="$F4" WATCHDOG_OSASCRIPT="$FO" WATCHDOG_LOG="$LOG" WATCHDOG_STATE="$STATE" \
    WATCHDOG_NUDGE_COOLDOWN=0 WATCHDOG_FREEZE_CMD="cat '$FIX'" bash "$W"
}

echo "── T15: v4 send — as watchdog, to exec and cio, logged sent, exit 0 ──"
make_mail4 0; real; rc=$?
[ "$rc" = 0 ] && ok "exit 0 on a sent alert" || no "rc=$rc on a sent alert"
tr '\n' ' ' < "$T/mail4.args" | grep -q -- "send --as watchdog --to exec cio --type fyi" \
  && ok "sends as watchdog to exec and cio" || no "args → $(tr '\n' ' ' < "$T/mail4.args" 2>/dev/null)"
grep -q "status: sent" "$LOG" && ok "log says sent" || no "log → $(cat "$LOG")"
[ -s "$T/osascript.calls" ] && ok "desktop notice shown first" || no "no desktop notice"

echo "── T16: the alert body states roles and status only (HOST condition 4) ──"
grep -q "docs" "$T/mail4.body" && grep -q "Status: stale" "$T/mail4.body" \
  && ok "body names the role and the status" || no "body → $(cat "$T/mail4.body")"
grep -qiE "01[0-9A-HJKMNP-TV-Z]{24}|action|run |re-prod|mailboxes/|[0-9]+h" "$T/mail4.body" \
  && no "body carries an id, an instruction, a path or a count → $(cat "$T/mail4.body")" || ok "no id, instruction, path or count in the body"

echo "── T17: a failed v4 send — logged with status only, desktop notice stands, exit 1 ──"
make_mail4 2; real; rc=$?
[ "$rc" = 1 ] && ok "exit 1 on a failed send" || no "rc=$rc on a failed send"
grep -q "desktop only (roles: docs; status: v4 send failed)" "$LOG" && ok "failure logged, roles and status only" || no "log → $(cat "$LOG")"
[ -s "$T/osascript.calls" ] && ok "desktop notice still shown" || no "no desktop notice on failure"
ls "$T"/mailboxes 2>/dev/null && no "a mailbox was written by hand" || ok "no hand-written mailbox fallback"

echo ""; echo "════ RESULT: $PASS passed, $FAIL failed ════"
[ "$FAIL" = 0 ] && exit 0 || exit 1
