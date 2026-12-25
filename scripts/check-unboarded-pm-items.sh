#!/usr/bin/env bash
# check-unboarded-pm-items.sh — PM-facing items that exist somewhere but have never reached a board.
#
# WHY (2026-09-18, Exec; surface 4 + the scan cadence are PM's design, same day):
#   "The board is the flag": if an item needing PM isn't on the attention board, PM has not been asked.
#   Three misses traced this morning had three different causes and ONE shape — a check ran, or a
#   person acted correctly, and the result landed where nothing downstream reads.
#
#   The sharpest: mail triage moves a memo inbox/ -> read/, and the board's mail sweep only looked at
#   inbox/. HOST's alpha-tester invite arrived and was triaged in the SAME COMMIT, 3h27m after that
#   day's board compiled, then sat unsurfaced for five days.
#   ** A memo left rotting unread WOULD have been caught. Prompt triage is what hid it. **
#   Diligence is the failure mode, so more diligence cannot fix it — only a check that looks at the
#   surface triage moves things TO.
#
#   PM's generalization, which is why this runs at TRIAGE and not only at board-compile:
#   "maybe triage needs to scan for recent changes in the full tree, including newly read mail since
#   last time-of-scan?" Triage happens every fire; a board compiles occasionally. Scanning at triage
#   catches things in hours instead of between boards — and "full tree" is what adds surface 4,
#   commit-message bodies, which is where the Apache-2.0 copyright flag sat unanswered for 16 days.
#
# WHAT IT IS NOT: it does not judge whether an item needs PM. It surfaces candidates and states its
#   coverage. Read-only, advisory, no verdicts. It cannot read intent and says so rather than guessing.
#
# Usage:
#   scripts/check-unboarded-pm-items.sh [role]              # window = last board compile
#   scripts/check-unboarded-pm-items.sh [role] --since-last-scan
#   scripts/check-unboarded-pm-items.sh [role] --since-last-scan --record   # then stamp the marker
#   scripts/check-unboarded-pm-items.sh [role] --scope=role      # surfaces 1+3 only (role-scoped)
#   scripts/check-unboarded-pm-items.sh [role] --scope=global    # surfaces 2+4 only (cohort-wide)
#   BOARD_SINCE=2026-09-13 scripts/check-unboarded-pm-items.sh exec
#
# --scope (CIO ruling, 2026-09-19, on Exec's Q1 — mailboxes/*/read/proposal-exec-to-cio-...):
#   surfaces 1 (own read/) and 3 (own standing-items) are PER-ROLE — every role's own state.
#   surfaces 2 (PM's inbox) and 4 (commit bodies, --all) are COHORT-WIDE — identical for every
#   role. Running all 4 from every one of 11 roles' fires means surfaces 2+4 print the same
#   answer 11 times per cycle. Default (no --scope) still runs all 4, unchanged, for any caller
#   that wants the full picture (e.g. ad-hoc investigation) — --scope is opt-in, not a breaking
#   change to existing callers.

set -uo pipefail

ROLE="exec"; MODE="board"; RECORD=0; SCOPE="all"
for a in "$@"; do
  case "$a" in
    --since-last-scan) MODE="scan" ;;
    --record) RECORD=1 ;;
    --scope=role) SCOPE="role" ;;
    --scope=global) SCOPE="global" ;;
    --scope=all) SCOPE="all" ;;
    -*) echo "unknown flag: $a" >&2; exit 2 ;;
    *) ROLE="$a" ;;
  esac
done

cd "$(git rev-parse --show-toplevel)" || exit 2

PM_BOX="mailboxes/xian (ceo)/inbox"
READ_BOX="mailboxes/${ROLE}/read"
STANDING="dev/active/${ROLE}-standing-items.md"
# CIO ruling on Q2 (same thread): dev/active/ is sprint-cleaned (cleanup-dev-active skill), so a
# marker there silently degrades to the 24h default the day it gets swept — coverage narrows with
# no error, the exact m-44 shape this script's own header already warns about elsewhere. dev/state/
# is a new, NOT-sprint-cleaned home for small durable machine-state markers (as opposed to
# dev/active/'s human scratch/carry-forward role). (dev/heartbeats/ was the same kind of home until R3
# moved heartbeats out of git on 2026-10-12.)
# 2026-10-07: the marker is now GITIGNORED (per-seat local state, never read cross-seat). It survives
# sprint-cleaning and lives as long as the seat's stable Model-A worktree; a fresh worktree starts with
# the labelled 24h default below. Committing it cost ~111 commits/week and kept seats always-dirty.
MARKER="dev/state/${ROLE}-last-pm-scan"
mkdir -p dev/state

# 2026-10-14: the board is one living file now (dev/active/{role}-attention-rollup-current.html, rebuilt
# in place). The dated glob below kept matching the last dated board (09-19), so the window opened at
# 09-24 and surface 3 probed a dead file. Prefer the living file; the dated glob is the fallback.
BOARD=$(git ls-files "dev/active/${ROLE}-attention-rollup-current.html" 2>/dev/null)
[[ -z "$BOARD" ]] && BOARD=$(git ls-files "dev/*${ROLE}-cohort-attention-rollup-*.html" 2>/dev/null | sort | tail -1)

# ---- window -------------------------------------------------------------------------------------
if [[ -n "${BOARD_SINCE:-}" ]]; then
  SINCE="$BOARD_SINCE"; WSRC="BOARD_SINCE override"
elif [[ "$MODE" == "scan" && -s "$MARKER" ]]; then
  SINCE=$(head -1 "$MARKER"); WSRC="last recorded scan ($MARKER)"
elif [[ "$MODE" == "scan" ]]; then
  SINCE=$(date -v-1d +%Y-%m-%dT%H:%M:%S 2>/dev/null || date -d '1 day ago' +%Y-%m-%dT%H:%M:%S)
  WSRC="NO MARKER YET — defaulted to 24h (first run; --record to start the chain)"
elif [[ -n "$BOARD" ]]; then
  SINCE=$(git log --format=%aI -1 -- "$BOARD"); WSRC="commit time of the last board"
else
  SINCE=$(date -v-7d +%Y-%m-%dT%H:%M:%S 2>/dev/null || date -d '7 days ago' +%Y-%m-%dT%H:%M:%S)
  WSRC="NO PRIOR BOARD FOUND — defaulted to 7 days"
fi

echo "── unboarded PM items · role=${ROLE} · mode=${MODE} ────────────────"
echo "window starts: ${SINCE}"
echo "window source: ${WSRC}"
[[ -n "$BOARD" ]] && echo "latest board:  ${BOARD}"
echo

# addressed_to_pm <file> — TRUE only if PM is in the `to:` header, never `cc:`.
# ⚠️ This distinction is load-bearing and was learned the hard way: **cc is not briefing.** Cc'ing PM
# on an exchange with someone else does not brief them. The first version of this script matched on
# the FILENAME, and because `cc-pm` is the cohort's default habit it flagged 88 of 88 memos — a
# check that fires on everything is identical in value to one that fires on nothing.
# The memo is read through mailbox_root.py --show (2600 step 5), so this works in either mailbox
# mode, at the scan's pinned sha (MAIL_AT below). A memo not at that path reads as not addressed.
addressed_to_pm() {
  PIPER_MAIL_AT="$MAIL_AT" python3 scripts/mailbox_root.py --show "$1" 2>/dev/null \
    | awk '/^---[[:space:]]*$/{n++; next} n==1 && /^[Tt][Oo]:/{print; exit}' \
    | grep -qiE 'xian|\bpm\b|ceo'
}

# added_since <box>: the memos added under <box> after $SINCE, one repo-relative path per line, in
# ADDED; ADDED_RC is mailbox_root.py --added's exit (2600 step 5, plan "History readers"). It reads
# commit time on origin/main (fetched), in whichever repo holds the mail. 4 is "mail not measured":
# never read that as no mail. 5 (no such folder) is an empty box, as a git log of it was before.
# One fetch per scan, one snapshot (Arch 01MANQXKYH): the first read's "read at <sha>" line pins
# every later --added and --show to that commit through PIPER_MAIL_AT.
UNMEASURED=0
MAIL_AT=""
ERRF=$(mktemp "${TMPDIR:-/tmp}/unboarded.XXXXXX"); trap 'rm -f "$ERRF"' EXIT
added_since() {
  local out
  out=$(PIPER_MAIL_AT="$MAIL_AT" python3 scripts/mailbox_root.py --added "$SINCE" "$1" 2>"$ERRF"); ADDED_RC=$?
  [[ -n "$MAIL_AT" ]] || MAIL_AT=$(sed -nE 's/^mailbox_root: read at ([0-9a-f]{40})$/\1/p' "$ERRF" | head -1)
  ADDED=""
  if [[ "$ADDED_RC" -eq 0 ]]; then
    ADDED=$(printf '%s\n' "$out" | cut -f2- | sed '/^$/d' | sed "s|^|$1/|" | sort -u)
  elif [[ "$ADDED_RC" -ne 5 ]]; then
    UNMEASURED=1
  fi
}

N1=0; N1_ALL=0; N2=0; N2_ALL=0; N3=0; N3U=0; N4=0
RAN1=0; RAN2=0; RAN3=0; RAN4=0

if [[ "$SCOPE" != "global" ]]; then
RAN1=1
echo "1. MAIL TRIAGED TO read/ IN THE WINDOW — the surface triage moves things TO"
added_since "$READ_BOX"; TRIAGED="$ADDED"
N1_ALL=$(printf '%s' "$TRIAGED" | grep -c . || true); N1=0
if [[ "$ADDED_RC" -ne 0 && "$ADDED_RC" -ne 5 ]]; then
  N1="not measured"; N1_ALL="not measured"
  echo "   ⚠️ mail not measured (mailbox_root.py --added exit ${ADDED_RC}): NOT a clear."
elif [[ "$N1_ALL" -gt 0 ]]; then
  while IFS= read -r f; do
    [[ -z "$f" ]] && continue
    addressed_to_pm "$f" || continue           # to: PM only — cc is not briefing
    N1=$((N1+1)); printf '   %s\n' "$(basename "$f")"
  done <<< "$TRIAGED"
fi
[[ "$N1" == "0" ]] && echo "   none addressed to PM."
[[ "$N1" == "not measured" ]] || echo "   → ${N1} of ${N1_ALL} triaged memos name PM in \`to:\` (cc-only deliberately excluded)."
echo
fi

if [[ "$SCOPE" != "role" ]]; then
RAN2=1
echo "2. MEMOS LANDED IN PM'S INBOX IN THE WINDOW, ADDRESSED TO PM"
added_since "$PM_BOX"; PMNEW="$ADDED"
N2_ALL=$(printf '%s' "$PMNEW" | grep -c . || true); N2=0
if [[ "$ADDED_RC" -ne 0 && "$ADDED_RC" -ne 5 ]]; then
  N2="not measured"; N2_ALL="not measured"
  echo "   ⚠️ mail not measured (mailbox_root.py --added exit ${ADDED_RC}): NOT a clear."
elif [[ "$N2_ALL" -gt 0 ]]; then
  while IFS= read -r f; do
    [[ -z "$f" ]] && continue
    addressed_to_pm "$f" || continue
    N2=$((N2+1)); printf '   %s\n' "$(basename "$f")"
  done <<< "$PMNEW"
fi
if [[ "$N2" == "not measured" ]]; then
  :
elif [[ "$N2" -eq 0 ]]; then
  echo "   ⚠️ RETIRED SURFACE (PM retired their mailbox 2026-10-03): zero here means NOTHING NOW — nobody writes to it."
  echo "      PM-bound mail arrives in Exec's own inbox; that is read at every fire, not by this scan. A gap, not a clear."
else
  echo "   → ${N2} of ${N2_ALL} landed memos are addressed TO PM (post-retirement writes: someone is still using the old route)."
fi
echo
fi

# ---- 3. standing-items rows self-declaring a PM block --------------------------------------------
if [[ "$SCOPE" != "global" ]]; then
RAN3=1
echo "3. ROWS IN ${STANDING} SELF-DECLARING A PM BLOCK"
N3=0; N3U=0
if [[ ! -f "$STANDING" ]]; then
  echo "   (no standing-items file for this role — no coverage here, not a clean result)"
else
  ROWS=$(grep -nE '^\|' "$STANDING" | grep -v '~~' | grep -iE 'blocked on pm|awaiting pm|PM decision' || true)
  N3=$(printf '%s' "$ROWS" | grep -c . || true)
  if [[ "$N3" -eq 0 ]]; then echo "   none open."; else
    while IFS= read -r row; do
      [[ -z "$row" ]] && continue
      ln=${row%%:*}
      item=$(printf '%s' "$row" | awk -F'|' '{print $3}' | tr -d '*`~' | sed 's/^ *//;s/ *$//')
      probe=$(printf '%s' "$item" | tr 'A-Z' 'a-z' | grep -oE '[a-z]{5,}' | head -3 | tr '\n' ' ')
      # ⚠️ m-44 guard, and this script committed the exact error it exists to catch: the first
      # version reported "NOT ON BOARD" when the probe was EMPTY — i.e. when it had measured
      # nothing at all. It did that to row 16 ("PM's six-item test round", whose words are all too
      # short), which WAS on the board. A verdict from a check that ran on nothing is m-44 wearing
      # a result's clothing. Three outcomes now, never two.
      if [[ -z "$BOARD" ]]; then       hit="NO BOARD"
      elif [[ -z "$probe" ]]; then     hit="UNTESTABLE"
      else
        found=1; for w in $probe; do grep -qi -- "$w" "$BOARD" || found=0; done
        if [[ "$found" -eq 1 ]]; then hit="on board"; else hit="NOT ON BOARD"; fi
      fi
      [[ "$hit" == "NOT ON BOARD" || "$hit" == "UNTESTABLE" ]] && N3U=$((N3U+1))
      printf '   %-13s L%-4s %s\n' "$hit" "$ln" "${item:0:76}"
    done <<< "$ROWS"
  fi
fi
echo "   → ${N3} open PM-blocked row(s); ${N3U} NOT confirmed present on the latest board"
echo "     (that count includes UNTESTABLE rows — not-confirmed is not the same as not-there)."
echo "     ⚠️  Keyword probe against the board's HTML: false 'on board' on common words, false"
echo "        'NOT ON BOARD' when the board rephrased it. Every line is a candidate to eyeball."
echo
fi

# ---- 4. COMMIT MESSAGE BODIES (PM's "full tree" — the 16-day Apache-2.0 hole) ---------------------
if [[ "$SCOPE" != "role" ]]; then
RAN4=1
echo "4. COMMIT MESSAGES IN THE WINDOW THAT FLAG SOMETHING FOR PM"
PAT='flagging (to|for) PM|for PM.s (confirmation|call|ruling|decision)|needs PM|PM to (confirm|decide|rule)|awaiting PM|not asserting it as settled|unowned'
CM=$(git log --since="$SINCE" --format='%h%x09%s%x09%b' --all 2>/dev/null | grep -iE "$PAT" | head -20 || true)
N4=$(printf '%s' "$CM" | grep -c . || true)
if [[ "$N4" -eq 0 ]]; then echo "   none."; else
  printf '%s\n' "$CM" | cut -c1-150 | sed 's/^/   /'
fi
echo "   → ${N4} commit(s). This is the surface that hid the Apache-2.0 copyright flag for 16 days:"
echo "     a commit body saying 'flagging to PM for confirmation' is NOT flagging. The board is."
echo
fi

# ---- marker ---------------------------------------------------------------------------------------
if [[ "$RECORD" -eq 1 && "$UNMEASURED" -eq 1 ]]; then
  echo "NOT recording the scan time: a mail surface was not measured, so the next scan keeps this window."
  echo
elif [[ "$RECORD" -eq 1 ]]; then
  date -u +%Y-%m-%dT%H:%M:%SZ > "$MARKER"
  echo "recorded scan time to ${MARKER} ($(cat "$MARKER"))"
  echo
fi

SCANNED_LIST=""
[[ "$RAN1" -eq 1 ]] && SCANNED_LIST="${SCANNED_LIST}  · mailboxes/${ROLE}/read/           ${N1} added
"
[[ "$RAN2" -eq 1 ]] && SCANNED_LIST="${SCANNED_LIST}  · ${PM_BOX}/    ${N2} added
"
[[ "$RAN3" -eq 1 ]] && SCANNED_LIST="${SCANNED_LIST}  · ${STANDING}   ${N3} open PM rows (${N3U} unmatched)
"
[[ "$RAN4" -eq 1 ]] && SCANNED_LIST="${SCANNED_LIST}  · commit message bodies (--all)     ${N4} flagged
"
SCANNED_COUNT=$((RAN1 + RAN2 + RAN3 + RAN4))

cat <<EOF
── coverage ────────────────────────────────────────────────────────
role '${ROLE}', window from ${SINCE}, scope=${SCOPE}. Surfaces scanned — ${SCANNED_COUNT} of 4:
${SCANNED_LIST}
  ⚠️ Deliberately NOT summed into one number, even within scope. The surfaces measure different
     things at different confidence, and a single "N candidates" figure would imply they are
     comparable. ${SCANNED_COUNT} of 4 is the scan's own denominator — with --scope=role or
     --scope=global, the other two surfaces were not run this call, not run-and-clean; call with
     no --scope (or --scope=all) for the full 4-surface picture.

NOT scanned — real gaps, do not infer safety from their absence:
  · GitHub issue comments — not a signalling surface by norm, but flags land there anyway
  · other roles' standing-items files — only '${ROLE}'; pass a role name to widen
  · the CONTENT of any memo — every flag above is a filename or regex heuristic
  · anything raised only in conversation and never written down

A clean run means "nothing found on the four surfaces above." It is NOT a claim that nothing
needs PM. Advisory: surfaces candidates, decides nothing.
EOF
exit 0