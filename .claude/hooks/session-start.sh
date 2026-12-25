#!/usr/bin/env bash
# session-start.sh — Enhanced SessionStart hook for Piper Morgan (#853)
# Concept: docs/internal/operations/hooks-registry.md (index); see the row for this hook.
#
# Performs four checks at agent session start:
#   1. Session log continuity (find today's log, warn if resuming)
#   2. Mailbox check (count unread messages)
#   3. Briefing freshness (warn if BRIEFING-CURRENT-STATE.md > 7 days old)
#   4. Role identity injection (8. role card from the briefing, outside the budget)
#
# Token budget: Total stdout must stay under 500 characters.
# Safety: Must NEVER exit non-zero (exit 2 blocks agent start).

set -uo pipefail

# Project root — resolve relative to this script's location
PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

output=""

# ─── 0. Mailbox manifest regeneration (deliver-mail b1) ─────────────────────
# Files in inbox/read are authoritative; MANIFEST.md is a derivative artifact.
# Regenerate quietly at session start so unread counts are accurate.
# Safety: --quiet suppresses per-file output; 2>/dev/null prevents stderr leak;
# script exits 0 on any error path so this never blocks session start.
if [ -x "$PROJECT_ROOT/scripts/regenerate-mailbox-manifests.py" ]; then
    # Only regenerate on main — the canonical home of mailbox MANIFESTs (they're committed there).
    # On a feature-branch worktree this regen just creates unstaged noise that breaks rebases (the
    # "git checkout -- mailboxes/ before every rebase" tax); mailbox writes go via the main-checkout
    # bridge, never on feature branches, so a worktree never needs to regenerate. Streamlining #1 (6/15).
    _cur_branch=$(git -C "$PROJECT_ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
    if [ "$_cur_branch" = "main" ]; then
        "$PROJECT_ROOT/scripts/regenerate-mailbox-manifests.py" --quiet >/dev/null 2>&1 || true
    fi
fi

# ─── 1. Session Log Continuity ────────────────────────────────────────────────
TODAY=$(date +%Y-%m-%d)
YEAR=$(date +%Y)
MONTH=$(date +%m)
DAY=$(date +%d)
LOG_DIR="$PROJECT_ROOT/dev/$YEAR/$MONTH/$DAY"

if [ -d "$LOG_DIR" ]; then
    # List today's session logs (any role). Agent should resume their own if listed.
    # Matches both formats (backward-compatible, same as section 6/7):
    #   New (2026-06-29+): YYYY-MM-DD-HHMM-{role}-code-log.md
    #   Old (pre-2026-06-29): YYYY-MM-DD-HHMM-{role}-code-opus-log.md (or -sonnet-/-haiku-)
    # #1153-adjacent fix (2026-07-03): this glob was missed in the 6/29 naming-convention
    # pass — it still required "-opus-log.md" so this signal silently stopped firing for
    # any new-format log. Section 6 got the fix; this one didn't.
    #
    # ⚠️ BUDGET FIX 2026-07-30 (Docs): this line used to emit FULL FILENAMES for every
    # role, which at a full cohort was 380 of the 480-char budget — 80% — spent on
    # information the agent does not need (nine of the ten names are other roles').
    # Everything after the mailbox line was therefore being silently truncated away:
    # XPOLL BRIEF (that section removed 2026-12-23), DOCS AUDIT, ROLE, per-role briefing freshness, and the MEM-975
    # delta signal. The docs-audit reminder added 2026-07-28 was measured at 495/500
    # on the day it shipped and was crowded out within days — it worked for about one
    # day and then stopped, silently.
    #
    # Emitting role SLUGS instead costs ~96 chars and frees ~284. The agent needs to
    # know whether ITS OWN log exists and roughly who else is up; it does not need
    # nine filenames it will never open. Same failure family as the rest of this
    # week: a mechanism that runs, produces correct output, and delivers nothing.
    #
    # Slug guard is deliberately identical to section 6's (#1153): require the exact
    # YYYY-MM-DD-HHMM- prefix before the positional strip, so a non-conforming name
    # is skipped rather than mangled into a bogus slug.
    SLUGS_TODAY=""
    LOG_COUNT=0
    for _log in "$LOG_DIR"/*-log.md; do
        [ -f "$_log" ] || continue
        _base=$(basename "$_log")
        case "$_base" in
            [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9]-*-log.md) ;;
            *) continue ;;
        esac
        _s=${_base#????-??-??-????-}
        _s=${_s%-opus-log.md}
        _s=${_s%-sonnet-log.md}
        _s=${_s%-haiku-log.md}
        _s=${_s%-log.md}
        _s=${_s%-code}
        case " $SLUGS_TODAY " in *" $_s "*) continue;; esac
        SLUGS_TODAY="$SLUGS_TODAY $_s"
        LOG_COUNT=$((LOG_COUNT + 1))
    done
    if [ "$LOG_COUNT" -gt 0 ]; then
        output+="SESSION LOGS TODAY ($LOG_COUNT):${SLUGS_TODAY} — resume yours if listed."$'\n'
    fi
fi

# ─── 1b. Branch/Worktree Check (CXO gap, 2026-07-01) ─────────────────────────
# Backup-account sessions don't auto-create an ephemeral worktree — the agent
# lands directly on shared main. Surfaced when CXO's Jun 30 → Jul 1 session
# committed on main and picked up other agents' + PM's uncommitted state.
# Detection: a worktree checkout can never be on branch `main` (git refuses to
# check out a branch that's already checked out elsewhere, and main lives in
# the primary checkout) — so branch==main implies "this IS the main checkout."
# Detached-HEAD worktrees (e.g. Belt-4 spawn-fresh) report "HEAD", not "main",
# so they correctly don't trigger this.
CUR_BRANCH=$(git -C "$PROJECT_ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
if [ "$CUR_BRANCH" = "main" ]; then
    output+="BRANCH: main (shared checkout, not a worktree) — substantive work needs a worktree (CLAUDE.md); mailbox/housekeeping-only is fine here."$'\n'
fi

# ─── 2. Mailbox Check (all role inboxes) ─────────────────────────────────────
# Counts come from scripts/mailbox_root.py --counts (2600 step 5), which reads wherever the mail lives:
# this worktree before cutover, the private clone's origin/main after. Called with an explicit cwd AND
# the git environment cleared (Arch 01MAMYAFR3: a hook says which; this one does both). Counts only,
# never a memo's text (HOST 01MANBMQC6). A failed read prints "not measured", never "all empty".
# One fetch try, not three: at most PIPER_MAIL_FETCH_TIMEOUT (10 s) when GitHub doesn't answer
# (HOST 01MANDEEY3, Arch 01MANE1P1B).
UNREAD_SUMMARY=""
MAIL_RC=0
COUNTS=""
if [ -f "$PROJECT_ROOT/scripts/mailbox_root.py" ]; then
    COUNTS=$(cd "$PROJECT_ROOT" && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE PIPER_MAIL_FETCH_TRIES=1 \
        python3 "$PROJECT_ROOT/scripts/mailbox_root.py" --counts 2>/dev/null) || MAIL_RC=$?
else
    MAIL_RC=127
fi
while IFS=$'\t' read -r role count; do
    [ -n "$role" ] && UNREAD_SUMMARY+="$role:$count "
done <<< "$COUNTS"

if [ "$MAIL_RC" -ne 0 ]; then
    output+="MAILBOXES: mail not measured (mailbox_root.py exit $MAIL_RC)"$'\n'
elif [ -n "$UNREAD_SUMMARY" ]; then
    output+="MAILBOXES WITH UNREAD: ${UNREAD_SUMMARY% }"$'\n'
else
    output+="MAILBOXES: all empty"$'\n'
fi

# ─── 3. Briefing Freshness ───────────────────────────────────────────────────
# Uses the file's last COMMIT date (git log), not filesystem mtime (PM-requested
# investigation, 2026-07-10, via Lead Dev — "agents keep telling PM this file is
# stale when it was recently updated"). Root cause: filesystem mtime is decoupled
# from content freshness in a multi-worktree environment. `git worktree add`
# stamps every checked-out file with a fresh "now" mtime regardless of when its
# content last actually changed, and a long-lived worktree's on-disk mtime for a
# file it hasn't happened to re-touch reflects whenever it was last checked out
# or synced — neither has anything to do with when the CONTENT was last updated
# on origin. git's commit date does, and needs no network call (walks local
# HEAD's already-known history — no `git fetch` added to keep this hook fast).
# This was one of at least two independent staleness-loop causes; the other
# (banner/footer/frontmatter date fields drifting out of sync with each other)
# is a doc-convention issue, not a code bug — flagged separately, not fixed here.
BRIEFING="$PROJECT_ROOT/docs/briefing/BRIEFING-CURRENT-STATE.md"

if [ -f "$BRIEFING" ]; then
    LAST_COMMIT_EPOCH=$(git -C "$PROJECT_ROOT" log -1 --format=%ct -- "$BRIEFING" 2>/dev/null)
    if [ -n "$LAST_COMMIT_EPOCH" ]; then
        NOW_EPOCH=$(date +%s)
        AGE_DAYS=$(( (NOW_EPOCH - LAST_COMMIT_EPOCH) / 86400 ))

        if [ "$AGE_DAYS" -gt 7 ]; then
            MOD_DATE=$(date -r "$LAST_COMMIT_EPOCH" +%Y-%m-%d 2>/dev/null || date -d "@$LAST_COMMIT_EPOCH" +%Y-%m-%d 2>/dev/null || echo "unknown")
            output+="BRIEFING: STALE ($AGE_DAYS days, last $MOD_DATE) → refresh via update-current-state skill"$'\n'
        fi
    fi
fi

# ─── 4. Cross-Pollination Brief: removed 2026-12-23 ─────────────────────────
# The brief has been read at its URL since 2026-12-21 (CLAUDE.md session start step 4), and Janus
# stops writing docs/briefs/cross-pollination/current.md into this repo. A date check on that file
# would warn falsely in every session, and a fetch here would slow every start and add a way to
# fail. Exec 01MAJFYE0M (CIO built it; HOST and Arch review). The old block is in git history.

# ─── 4b. Weekly Docs Audit (PM-requested 2026-07-28) ─────────────────────────
# The FLY-AUDIT weekly docs audit issue is auto-generated Monday. PM asked for a
# START-routine reminder so it gets prioritized rather than drifting.
#
# Deliberately fires Mon-Thu, not Monday-only. PM's ask was "check if it's Monday"
# but a Monday-only reminder would not have caught the case that prompted this:
# the 2026-07-27 audit went unrun Monday and PM had to raise it Tuesday. Two of
# the last six weekly audits were never executed at all (#1402, #1049) — the
# failure mode is silent drift past Monday, so the reminder has to outlive Monday.
# Stops Thursday: past that the next Monday's audit is closer than the last one,
# and the correct move becomes close-as-superseded, not run-it-late.
#
# No network call — deliberately consistent with Sections 3/4, which avoid even a
# `git fetch` to keep session start fast. That means this cannot know whether the
# audit was already closed, so it is worded as a prompt to check, not an assertion
# that work is outstanding. Verifying is one `gh issue list` on the agent's side.
#
# Not role-gated: the hook cannot know which role is starting (see Section 4's
# note). Docs owns the audit, but cohort-wide visibility matches the existing
# BRIEFING-staleness norm in CLAUDE.md — any agent who notices may act.
DOW=$(date +%u)   # 1=Monday .. 7=Sunday
if [ "$DOW" -le 4 ]; then
    # Kept deliberately short: Section 2's mailbox line is variable-length and
    # grows with unread counts, and total stdout is budgeted at 500 chars. A
    # verbose reminder here can push the ROLE line off the end — measured at 495
    # chars on the day this was added. Check the issue with:
    #   gh issue list --label fly-audit --state open
    if [ "$DOW" -eq 1 ]; then
        output+="DOCS AUDIT: due today (Mon) — prioritize"$'\n'
    else
        output+="DOCS AUDIT: Mon's is $((DOW - 1))d old — prioritize if open"$'\n'
    fi
fi

# ─── 5. Role Identity ────────────────────────────────────────────────────────
# No default role — agent infers from PM assignment or existing session log.
# See CLAUDE.md: general-purpose agents use the `code` slug.
output+="ROLE: check PM assignment or today's session log (no default)"$'\n'

# ─── 6. Per-role briefing freshness ──────────────────────────────────────────
# Detect agent's role from today's session log filename slug, then check the
# corresponding BRIEFING-ESSENTIAL file's age. Warn if >14 days stale.
# Per PM 2026-05-12: 14 days exactly (limited bandwidth = shorter signal).
# Skipped slugs: eta (one-session role; not worth process), llm (legacy
# duplicate of LEAD-DEV; pending consolidation), bare code (no role).
# If multiple role logs exist today (rare), check each.
#
# Supports both filename formats (backward-compatible):
#   New (2026-06-29+): YYYY-MM-DD-HHMM-{role}-code-log.md
#   Old (pre-2026-06-29): YYYY-MM-DD-HHMM-{role}-code-opus-log.md (or -sonnet-)
if [ -d "$LOG_DIR" ]; then
    SEEN_SLUGS=""
    BRIEF_CHECKED=0
    BRIEF_STALE=0
    BRIEF_OLDEST=0
    for log in "$LOG_DIR"/*-log.md; do
        [ -f "$log" ] || continue
        # Extract slug from either old or new format.
        # Robust slug guard (#1153): require the exact digit YYYY-MM-DD-HHMM- prefix
        # before the positional strip. The old code blindly stripped ????-??-??-????-,
        # so a non-standard name like 2026-06-04-code-opus-log.md (no HHMM) had its
        # 4-char role "code" consumed as the HHMM field → slug="opus-log.md" → a
        # malformed delta-opus-log.md-*.md file. Skip non-conforming names instead.
        base=$(basename "$log")
        case "$base" in
            [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9]-*-log.md) ;;
            *) continue ;;
        esac
        stripped=${base#????-??-??-????-}
        stripped=${stripped%-opus-log.md}   # old format: strip -opus-log.md
        stripped=${stripped%-sonnet-log.md} # old format: strip -sonnet-log.md
        stripped=${stripped%-haiku-log.md}  # old format: strip -haiku-log.md
        stripped=${stripped%-log.md}        # new format: strip -log.md (no-op for old)
        slug=${stripped%-code}
        # Dedup
        case " $SEEN_SLUGS " in *" $slug "*) continue;; esac
        SEEN_SLUGS="$SEEN_SLUGS $slug"
        # Map slug → briefing filename (bash 3.2 compatible; no assoc array).
        # Skipped: eta (one-session role), llm (legacy duplicate of LEAD-DEV),
        # code (no-role general-purpose).
        case "$slug" in
            lead)  briefing_name="BRIEFING-ESSENTIAL-LEAD-DEV.md" ;;
            docs)  briefing_name="BRIEFING-ESSENTIAL-DOCS.md" ;;
            host)  briefing_name="BRIEFING-ESSENTIAL-HOST.md" ;;
            cio)   briefing_name="BRIEFING-ESSENTIAL-CIO.md" ;;
            cxo)   briefing_name="BRIEFING-ESSENTIAL-CXO.md" ;;
            ppm)   briefing_name="BRIEFING-ESSENTIAL-PPM.md" ;;
            exec)  briefing_name="BRIEFING-ESSENTIAL-CHIEF-STAFF.md" ;;
            comms) briefing_name="BRIEFING-ESSENTIAL-COMMS.md" ;;
            arch)  briefing_name="BRIEFING-ESSENTIAL-ARCHITECT.md" ;;
            pa)    briefing_name="BRIEFING-piper-alpha.md" ;;
            prog)  briefing_name="BRIEFING-ESSENTIAL-AGENT.md" ;;
            *)     continue ;;
        esac
        briefing_path="$PROJECT_ROOT/docs/briefing/$briefing_name"
        [ -f "$briefing_path" ] || continue
        # git commit date, not filesystem mtime — same fix + reasoning as Section 3
        # (2026-07-10). Loop bound to today's LOG_DIR only (~10-14 roles), so no
        # performance concern here the way Section 4's dev/-wide loop had.
        B_EPOCH=$(git -C "$PROJECT_ROOT" log -1 --format=%ct -- "$briefing_path" 2>/dev/null)
        [ -n "$B_EPOCH" ] || continue
        B_AGE=$(( ($(date +%s) - B_EPOCH) / 86400 ))
        BRIEF_CHECKED=$((BRIEF_CHECKED + 1))
        if [ "$B_AGE" -gt 14 ]; then
            BRIEF_STALE=$((BRIEF_STALE + 1))
            [ "$B_AGE" -gt "$BRIEF_OLDEST" ] && BRIEF_OLDEST=$B_AGE
        fi
    done
    # ⚠️ AGGREGATED 2026-07-30 (Docs). This emitted ONE LINE PER ROLE (~70 chars each).
    # At a full cohort that is ~700 chars against a 480-char budget — it alone blew the
    # budget and truncated everything after it, including its own tail. Reporting the
    # RATIO instead costs one line and is strictly more informative, per Arch's point
    # from the check-staleness finding the same day: "report the denominator, not just
    # the list — '33 of 36' is what made this land; a list of filenames reads as a
    # chore queue, the ratio reads as a systemic finding."
    #
    # It is also the honest shape here: when every role's briefing is stale, ten
    # identical STALE lines invite each agent to read it as their own lapse. The ratio
    # shows it is systemic. (All 10 were stale at 41 days when this was written.)
    if [ "$BRIEF_STALE" -gt 0 ]; then
        output+="ROLE BRIEFINGS: $BRIEF_STALE of $BRIEF_CHECKED stale (oldest ${BRIEF_OLDEST}d, >14d threshold)"$'\n'
    fi
fi

# ─── 7. Delta-since-last-session signal (MEM-975) ────────────────────────────
# Generate a "delta since last session" file for the role(s) opening today,
# and emit a one-line signal pointing at it. Per MEM-975 + CIO May 26 design
# (dev/active/mem-975-delta-generator-design.md). The script computes detail;
# the hook adds ~50 tokens of signal.
#
# Role detection: reuse SEEN_SLUGS from section 6 (today's logs). If no logs
# today, no signal emitted (script not invoked).
#
# Safety: script wrapped in || true; output captured via $(...); failures
# don't block session start.
DELTA_SCRIPT="$PROJECT_ROOT/scripts/generate-delta.py"
DELTA_ROLES=""
DELTA_COUNT=0
if [ -x "$DELTA_SCRIPT" ] && [ -n "${SEEN_SLUGS// /}" ]; then
    DELTA_SLUGS=""
    for slug in $SEEN_SLUGS; do
        # Skip slugs we don't expect to track deltas for
        case "$slug" in
            code|eta|llm) continue ;;
        esac
        DELTA_SLUGS="$DELTA_SLUGS $slug"
    done
    # One call for every role (2600 step 5; Arch 01MANQXKYH, HOST 01MANQVR9W): the new-memo list is
    # one mailbox_root.py read with one fetch, tried once (at most PIPER_MAIL_FETCH_TIMEOUT, 10 s).
    # The script prints each role whose delta FILE it wrote; failures are tolerated silently.
    if [ -n "${DELTA_SLUGS// /}" ]; then
        for slug in $(PIPER_MAIL_FETCH_TRIES=1 "$DELTA_SCRIPT" --roles "$DELTA_SLUGS" 2>/dev/null || true); do
            DELTA_ROLES="$DELTA_ROLES $slug"
            DELTA_COUNT=$((DELTA_COUNT + 1))
        done
    fi
    # ⚠️ AGGREGATED 2026-07-30 (Docs). This emitted ONE 130-CHAR SIGNAL PER ROLE —
    # ~1,300 chars at a full cohort, against a 490-char budget. One section was 2.6x
    # the entire budget, and nine of every ten lines were another role's delta, which
    # the reading agent will never open. It was the single largest consumer here and
    # the reason the tail of this hook had been undeliverable.
    #
    # Aggregating costs ~80 chars and loses nothing an agent needs: the delta FILES
    # are still generated per role (that is the valuable side effect), and the naming
    # pattern tells you how to find yours. Third instance of the same shape in this
    # one hook today — per-role detail emitted to a surface that cannot know which
    # role is reading it. Aggregate, and let the reader select.
    if [ "$DELTA_COUNT" -gt 0 ]; then
        output+="📋 Deltas ready for $DELTA_COUNT role(s):${DELTA_ROLES} — see dev/active/delta-{role}-$(date +%Y-%m-%d).md"$'\n'
    fi
fi

# ─── 8. Role card (xian approved 2026-10-13, via Exec) ───────────────────────
# A running seat reloads nothing that says what its role is for (HOST's cold-start
# test 10-12: 0.5 of 6 without a card, 6 of 6 with one). Print the card from the top
# of the role's briefing, at start and after every compaction. Role comes from the
# worktree folder name (~/Development/piper-morgan-worktrees/{role}); the shared
# checkout and a briefing with no card print nothing. Kept OUTSIDE the 490-char
# budget below so it is never cut; Claude Code's own cap on stdout is 10,000 chars.
card=""
_wt_parent=$(basename "$(dirname "$PROJECT_ROOT")")
_wt_role=$(basename "$PROJECT_ROOT")
if [ "$_wt_parent" = "piper-morgan-worktrees" ]; then
    case "$_wt_role" in
        lead)  _card_brief="BRIEFING-ESSENTIAL-LEAD-DEV.md" ;;
        exec)  _card_brief="BRIEFING-ESSENTIAL-CHIEF-STAFF.md" ;;
        arch)  _card_brief="BRIEFING-ESSENTIAL-ARCHITECT.md" ;;
        pa)    _card_brief="BRIEFING-piper-alpha.md" ;;
        prog)  _card_brief="BRIEFING-ESSENTIAL-AGENT.md" ;;
        *)     _card_brief="BRIEFING-ESSENTIAL-$(echo "$_wt_role" | tr '[:lower:]' '[:upper:]').md" ;;
    esac
    _card_path="$PROJECT_ROOT/docs/briefing/$_card_brief"
    if [ -f "$_card_path" ] && grep -q '^<!-- ROLE-CARD ' "$_card_path"; then
        card=$(awk '/^<!-- ROLE-CARD /{on=1; next} /^<!-- \/ROLE-CARD -->/{on=0} on' "$_card_path" 2>/dev/null | head -c 3000)
        _card_meta=$(grep -m1 '^<!-- ROLE-CARD ' "$_card_path")
        _card_upd=$(echo "$_card_meta" | sed -n 's/.*updated: \([0-9-]*\).*/\1/p')
        _card_max=$(echo "$_card_meta" | sed -n 's/.*max_age_days: \([0-9]*\).*/\1/p')
        _card_epoch=$(date -j -f %Y-%m-%d "$_card_upd" +%s 2>/dev/null || date -d "$_card_upd" +%s 2>/dev/null || echo "")
        if [ -n "$_card_epoch" ] && [ -n "$_card_max" ]; then
            _card_age=$(( ( $(date +%s) - _card_epoch ) / 86400 ))
            if [ "$_card_age" -gt "$_card_max" ]; then
                card+=$'\n'"⚠️ Card is ${_card_age} days old (max ${_card_max}): review it with xian via Exec."
            fi
        fi
    fi
fi

# ─── Output ───────────────────────────────────────────────────────────────────
if [ -n "$card" ]; then
    echo "$card"
    echo
fi
if [ -n "$output" ]; then
    # ⚠️ TRUNCATION MADE DIAGNOSTIC 2026-07-30 (Docs). This used to cut at a raw byte
    # offset — `${output:0:480}... (truncated)` — which severs a line mid-word and gives
    # no indication of HOW MUCH was lost. That is how the docs-audit reminder (added
    # 2026-07-28, measured at 495/500 the day it shipped) stopped being delivered within
    # days without anyone noticing: the hook kept running, kept producing it, and the
    # budget quietly ate it. A mechanism that runs, produces correct output, and delivers
    # nothing — this week's recurring shape.
    #
    # Now: cut on LINE boundaries and SAY WHAT WAS DROPPED. The point is not to save
    # bytes, it is that a suppressed line must be visibly suppressed. Silence that
    # reports itself is recoverable; silence that looks like completion is not.
    #
    # Ordering matters and is deliberate: the most actionable lines are emitted first
    # (log continuity, mail, then the periodic reminders), so if anything is dropped it
    # is the tail rather than the lede.
    # Reserve exactly enough for the notice, so kept-lines + notice lands UNDER the
    # budget rather than over it. (First cut of this kept 430 chars and then appended
    # a ~110-char notice — 540 total against a 490 budget, i.e. a budget fix that
    # broke the budget. Measured, not assumed.)
    _notice_reserve=80
    if [ ${#output} -gt 490 ]; then
        _kept=""
        _dropped=0
        while IFS= read -r _line; do
            [ -z "$_line" ] && continue
            if [ "$_dropped" -eq 0 ] && [ $(( ${#_kept} + ${#_line} + 1 )) -le $(( 490 - _notice_reserve )) ]; then
                _kept+="$_line"$'\n'
            else
                _dropped=$((_dropped + 1))
            fi
        done <<< "$output"
        if [ "$_dropped" -gt 0 ]; then
            _kept+="⚠️ $_dropped line(s) cut (hook budget) — run .claude/hooks/session-start.sh"$'\n'
        fi
        output="$_kept"
    fi
    echo "$output"
fi

exit 0
