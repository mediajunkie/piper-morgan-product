#!/usr/bin/env bash
# mail-send.sh v3 — push-to-ref mailbox bridge (#1259). Builds the mail commit as a git OBJECT on top
# of origin/main and pushes it straight to main — never touching a shared working tree or the local
# `main` ref. Eliminates the shared-checkout contention class BY CONSTRUCTION: sweep, strand,
# divergence, and untracked-residue all become impossible because no mail op mutates a shared tree.
#
# Same caller interface as v2:  mail-send.sh "mail(role): subject" <path> [path...]
# You still do the routing by hand first (write the memo, cc copies, sent mirror, inbox→read moves) —
# but you do it in YOUR OWN worktree (wherever you are), then pass those paths. No `cd` to the main
# checkout; the main checkout is never touched.
#
# How it works (design doc option B — docs/internal/operations/mailbox-bridge-transparency-design-2026-06-16.md):
#   base = origin/main
#   throwaway index seeded from base  (GIT_INDEX_FILE → a temp file, NOT the real index)
#   for each pathspec:
#     present in worktree → hash-object -w (write blob to the shared object store) + update-index --add
#     absent  in worktree → update-index --force-remove   (the delete half of a move)
#   tree = write-tree ; commit = commit-tree tree -p base ; push commit:main
#   non-FF (someone pushed first) → re-fetch, rebuild on the NEW tip, retry. Mailbox adds are unique
#   files, so the replay is clean (never conflicts). MANIFESTs are recipient-owned (one writer per
#   mailbox), so the blind replay is last-writer-wins only across a file no two agents share.
#
# Hook interaction: commit-tree is NOT `git commit`, so check-branch.sh (PreToolUse on git commit)
# doesn't fire — and that is correct: push-to-ref already achieves the hook's intent (mail lands on
# main immediately). The hook stays as the backstop for any interactive mail commits. Invariant intact.
#
# Env overrides (mainly for testing): PIPER_REPO (repo dir; default = current worktree toplevel),
#   PIPER_MAIL_REMOTE (default origin), PIPER_MAIL_BRANCH (default main).
#
# Two repos (issue 2600 step 4; Arch 01MAN8HMJ9, HOST 01MAN8KDK7, 12-24). SRC is the caller's top level: the
# memo files are read there and the guard scripts live there. MAIL is the repo the commit is built in and
# pushed to, named by scripts/mailbox_root.py. In "in-repo" mode (the default until the cutover) MAIL is SRC
# and this script behaves as before. In "clone" mode MAIL is the private mail clone, and:
#   - every MAIL git call goes through M(), which clears an inherited GIT_DIR, GIT_WORK_TREE and
#     GIT_INDEX_FILE (a hook's GIT_DIR wins over -C and would write into SRC);
#   - each memo is read ONCE into a private snapshot; every content guard and the blob read that copy;
#   - adds only: a missing path (a delete or the delete half of a move) is refused here, because filing
#     is built from origin/main by the step-5 filing tool; MAIL_EDIT_EXISTING is refused too, for now;
#   - a path already on MAIL's origin/main with other content is refused (no stale-base HEAD to compare);
#   - after a confirmed push, the sender's own copy (an ignored file in SRC) is deleted.
# Pushes are fast-forward only: a rejection re-fetches and rebuilds; this script never forces and never
# deletes a ref. Keep it that way (HOST 3). A failed MAIL push stops loudly: there is no fallback to the
# public repo or to an SSH remote, and an SSH remote on MAIL is refused (HOST 4).
#
# ⚠️ Probing this script by hand? Fetch + merge origin/main before staging your next fixture.
# The #1310 self-reconcile (below) removes just-sent paths from YOUR worktree right after a
# successful push — so if your probe's next step tries to `mv`/edit that same path without first
# syncing, the operation silently no-ops (file's already gone) and your "test" passes having
# tested nothing. Lead hit this 2026-08-26 verifying the inbox/read guard: the run reported success
# while the actual push it meant to test never happened. Caught only by reading stdout, not the
# exit code — same shape as the hook-probe confounds in CLAUDE.md, met here in the wild.
#
# ⚠️ LOCAL-BRANCH LAG (Agent 360 v0.4, 5 independent respondents, 2026-08-27 — the cheapest fix in
# the whole synthesis, documented here rather than fixed in code because there is nothing to fix:
# push-to-ref is deliberately branch-agnostic). A successful send lands the commit on origin/main —
# but it does NOT touch your local branch's HEAD, upstream, or reflog. Any command that inspects
# local git state right after a send (`git log`, `git status`, `git log origin/main..HEAD`, a
# freeze-check reading local heartbeats) reads a snapshot that is now one commit stale relative to
# what you just pushed, until you `git fetch origin main` (and merge, if you need the content
# locally). This is the send-side twin of the #1310 self-reconcile note above — that one covers your
# WORKING TREE for the exact paths you passed; this one covers your BRANCH/REF state for everything
# else. Fetch+merge origin/main before inspecting local state after any push-to-ref call.
set -uo pipefail

REPO="${PIPER_REPO:-$(git rev-parse --show-toplevel 2>/dev/null)}"
[ -n "$REPO" ] || { echo "mail-send: not in a git repo (set PIPER_REPO)" >&2; exit 2; }
MSG="${1:-}"; shift || true
if [ -z "$MSG" ] || [ "$#" -eq 0 ]; then
    echo 'usage: mail-send.sh "mail(role): subject" <path> [path...]   (explicit mailbox paths)' >&2; exit 2
fi
G() { git -C "$REPO" "$@"; }
SRC="$REPO"
# Which repo the mail goes to (2600 step 3's helper). A tree without the helper is an old one: in-repo.
# The helper runs with the git environment cleared (Arch: a hook's GIT_DIR must not choose the repo).
MAIL_MODE="in-repo"; MAIL="$SRC"
if [ -f "$SRC/scripts/mailbox_root.py" ]; then
    MAIL_MODE=$(cd "$SRC" && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE python3 "$SRC/scripts/mailbox_root.py" --mode) \
        || { echo "mail-send: ⛔ could not read the mailbox mode (scripts/mailbox_root.py); nothing was sent." >&2; exit 1; }
    if [ "$MAIL_MODE" = "clone" ]; then
        MAIL=$(cd "$SRC" && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE python3 "$SRC/scripts/mailbox_root.py" --repo) \
            || { echo "mail-send: ⛔ the mail clone is missing or not a checkout (see above); nothing was sent, and nothing falls back to this repo." >&2; exit 1; }
    fi
fi
# Every git call on MAIL. MIDX, when set, is the one index this script means to use (its temp index).
M() {
    if [ -n "${MIDX:-}" ]; then
        env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE GIT_INDEX_FILE="$MIDX" git -C "$MAIL" "$@"
    else
        env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE git -C "$MAIL" "$@"
    fi
}
clone_mode() { [ "$MAIL_MODE" = "clone" ]; }
ROOT="$SRC"      # where the guards read each memo: SRC in-repo, the snapshot in clone mode
GCWD="$PWD"      # the bearer lint's working directory (the caller's, as before, in-repo)
SNAP=""

# --- #1691 AUTO-CLOSE GUARD + #1845 BEARER GUARD on the SUBJECT: it's a commit message on main --
# "ask(ppm): close #1677/#1488 properly" closed #1677 from this exact path on 2026-08-28 —
# nobody decided anything; GitHub's parser read a close-keyword next to #N. commit-tree bypasses
# every git hook, so the guard lives HERE. Reword, or add the trailer `Auto-Close: intentional`.
# Concept: docs/internal/operations/commit-message-guards.md (doorway 2).
# check_autoclose_keywords.py ALSO scans the subject for a bearer-credential shape (#1845, added
# 2026-10-04): a full invite token sat in a commit SUBJECT on main (`7941ae4b97`) — the --files
# bearer check below only ever looked at the memo BODY, never this $MSG string. The detailed
# reason (auto-close vs. bearer vs. both) is printed by the script itself, above this line.
if ! printf '%s' "$MSG" | python3 "$REPO/scripts/check_autoclose_keywords.py" -; then
    echo "mail-send: ⛔ REFUSING — the subject above failed the commit-message guard (auto-close #1691 and/or bearer-credential #1845; see reason above). Nothing was sent." >&2
    exit 1
fi

# Scope guard: mailbox paths only — this is the mailbox bridge, not a general committer.
for f in "$@"; do
    case "$f" in mailboxes/*) ;; *) echo "mail-send: refusing non-mailbox path: $f" >&2; exit 2 ;; esac
    # A '..' segment would leave mailboxes/, and the after-send reconcile deletes by this path (HOST, 01MANA3EYE).
    case "/$f/" in */../*|*/./*) echo "mail-send: ⛔ REFUSING '$f' — a mailbox path may not hold a '..' or '.' segment. Nothing was sent." >&2; exit 2 ;; esac
done

# --- Clone mode: refusals, the remote check, then the one read of each memo (HOST 1) ----------------
if clone_mode; then
    if [ -n "${MAIL_EDIT_EXISTING:-}" ]; then
        echo "mail-send: ⛔ REFUSING — MAIL_EDIT_EXISTING isn't available in clone mode yet (edits to mail already on the mail repo come with the step-5 filing tool). Nothing was sent." >&2
        exit 2
    fi
    for f in "$@"; do
        if [ ! -f "$SRC/$f" ]; then
            echo "mail-send: ⛔ REFUSING — '$f' isn't in this worktree. In clone mode this script only adds mail; a delete or the delete half of a move is built from origin/main by the filing tool (2600 step 5). Nothing was sent." >&2
            exit 2
        fi
    done
    mail_url=$(M remote get-url "${PIPER_MAIL_REMOTE:-origin}" 2>/dev/null) \
        || { echo "mail-send: ⛔ the mail clone has no remote '${PIPER_MAIL_REMOTE:-origin}'; nothing was sent." >&2; exit 1; }
    case "$mail_url" in
        git@*|ssh://*) echo "mail-send: ⛔ REFUSING — the mail clone's remote is SSH; it must be HTTPS with the App's credential helper (HOST 4). Nothing was sent." >&2; exit 1 ;;
    esac
    # stamp-now writes the clock into a `date: now` memo, so it runs on the sender's file before the read.
    (cd "$SRC" && python3 "$SRC/scripts/stamp_check.py" --stamp-now "$@")
    SNAP="$(mktemp -d "${TMPDIR:-/tmp}/mail-snap.XXXXXX")" || { echo "mail-send: mktemp failed" >&2; exit 1; }
    for f in "$@"; do
        mkdir -p "$SNAP/$(dirname "$f")" && cp "$SRC/$f" "$SNAP/$f" \
            || { echo "mail-send: could not read '$f'; nothing was sent." >&2; rm -rf "$SNAP"; exit 1; }
    done
    ROOT="$SNAP"; GCWD="$SNAP"
fi

# --- #1845 BEARER GUARD at the doorway: a credential shape in a memo never reaches main -------
# The CI gate runs AFTER the push, so a memo carrying a token turned main red twice in twelve
# hours (2026-09-24 22:10, 2026-09-25 09:4x) and stayed red until someone noticed. Same shape
# as the #1691 check above: refuse here, where the sender can still fix the memo. Masked forms
# (ABCD…WXYZ) and obviously-fake placeholders pass; a real credential shape does not. The
# baseline is NOT consulted — a baselined historical hit lives in dev/docs, never in mail.
if ! (cd "$GCWD" && python3 "$REPO/scripts/mailbox_bearer_lint.py" --files "$@"); then
    echo "mail-send: ⛔ REFUSING — a passed memo carries a bearer-credential shape (#1845). Mask it (ABCD…WXYZ) and re-run. Nothing was sent." >&2
    exit 1
fi

# --- ROSTER NAME CHECK at the doorway (issue 2599, CIO 2026-12-09, HOST's condition): mail-send.sh builds its
# commit with commit-tree, so the git pre-commit hook (and the roster check in check-branch.sh) never sees it.
# Run the same check on the lines the passed files add over origin/main. Exit 1 refuses; 0 (clean, no hash
# file, or PIPER_ROSTER_OVERRIDE) and 3 (could not run) let the send through. The word is never printed.
if [ -f "$REPO/scripts/roster_name_check.py" ]; then
    if clone_mode; then
        (cd "$ROOT" && python3 "$REPO/scripts/roster_name_check.py" --repo "$MAIL" --against "${PIPER_MAIL_REMOTE:-origin}/${PIPER_MAIL_BRANCH:-main}" "$@")
    else
        (cd "$REPO" && python3 "$REPO/scripts/roster_name_check.py" --against "${PIPER_MAIL_REMOTE:-origin}/${PIPER_MAIL_BRANCH:-main}" "$@")
    fi
    if [ $? -eq 1 ]; then
        echo "mail-send: ⛔ REFUSING — rule 8, see the roster check above. Nothing was sent." >&2
        exit 1
    fi
fi

# --- #1923 PATH-LENGTH GUARD at the doorway: the #1616 Windows-length lint is CI-only by design --
# so the sender never sees it. A 181-char cc path from a retraction kept main red ~2.5h on 2026-10-03.
# Same shape as the guards above: refuse here, where the sender can still rename. Uses the lint's OWN
# cap and grandfathering key, so a triage move of an already-baselined long memo (inbox -> read) still
# passes. Only paths being ADDED (present on disk) are checked; the removed side of a move is not.
if ! python3 - "$REPO" "$ROOT" "$@" <<'PYEOF'
import sys
from pathlib import Path
repo = Path(sys.argv[1]); root = Path(sys.argv[2]); sys.path.insert(0, str(repo / "scripts"))
from mailbox_filename_lint import MAX_PATH_LENGTH, _grandfather_key
base_f = repo / ".mailbox-filename-lint-baseline.txt"
base = {_grandfather_key(l) for l in base_f.read_text().splitlines() if l.strip()} if base_f.exists() else set()
bad = [p for p in sys.argv[3:] if (root / p).is_file() and len(p) > MAX_PATH_LENGTH and _grandfather_key(p) not in base]
for p in bad:
    print(f"  {p}  ({len(p)} chars > {MAX_PATH_LENGTH})", file=sys.stderr)
sys.exit(1 if bad else 0)
PYEOF
then
    echo "mail-send: ⛔ REFUSING — the path(s) above exceed the ${MAX_PATH_LENGTH:-180}-char mailbox cap (#1616/#1923) and would turn main red. Shorten the filename and re-run. Nothing was sent." >&2
    exit 1
fi

# --- #1743 NESTING GUARD at the doorway: a filing move that lands in mailboxes/<role>/inbox/read/ (a
# `mv x read/` run from inside inbox/) is caught by CI's mailbox-nesting-lint only after the push. Arch's
# 21:34 and 21:53 filings on 2026-10-23 kept Code Quality red on main. Same shape as the guards above,
# with the lint's own carve-out: only read/archive/... (the quarterly archival) may sit below a box.
# Only paths present on disk are checked; the removed side of a move is not.
if ! python3 - "$ROOT" "$@" <<'PYEOF'
import sys
from pathlib import Path
repo = Path(sys.argv[1])
bad = []
for p in sys.argv[2:]:
    parts = Path(p).parts
    if len(parts) < 2 or parts[0] != "mailboxes" or not (repo / p).is_file():
        continue
    rel = parts[1:]
    if len(rel) > 3 and not (rel[1] == "read" and rel[2] == "archive"):
        bad.append(p)
for p in bad:
    print(f"  {p}", file=sys.stderr)
sys.exit(1 if bad else 0)
PYEOF
then
    echo "mail-send: ⛔ REFUSING: the path(s) above sit below mailboxes/<role>/<box>/ (#1743), which turns Code Quality red. File with mv into mailboxes/<role>/read/ (not inbox/read/) and re-run. Nothing was sent." >&2
    exit 1
fi

# --- EDIT-EXISTING MODE (CIO 2026-12-09, Lead's ask 01M9EZP4WW): a reviewed content edit to mail files that
# already exist on origin/main (the company-name change; S2's later sweeps) is not a new send. The stamp,
# draft-age and v4-route checks below judge NEW memos, so an old copy keeps its original date: and its
# v4-only parties and is refused by both. MAIL_EDIT_EXISTING='<why>' skips only those three, and only after
# every passed path is checked to exist on origin/main and on disk (no add, no delete, no move rides this
# mode). It also needs MAIL_EDIT_REVIEWED='<the pass on this diff>' and takes at most MAIL_EDIT_MAX (500)
# paths (HOST's conditions, 01M9F08FDC); the change's patch-id goes in the body and the log so it can be
# compared with the diff the reviewer passed (HOST 01M9F0XM63); each use is logged in the git common dir's piper-mail-edit.log. Every other guard here still runs: the subject, bearer, path-length, nesting, gravestone and
# retired-box guards above and below, the #1731 stale-base refusal and the #1840 intent check. The reason
# goes into the commit body.
EDIT_MODE=""
DRAFT_AGE=""   # set below for new mail; edit mode skips that step, and set -u stops on an unset read (Lead, 12-09)
if [ -n "${MAIL_EDIT_EXISTING:-}" ]; then
    if [ -z "${MAIL_EDIT_REVIEWED:-}" ]; then
        echo "mail-send: ⛔ REFUSING — MAIL_EDIT_EXISTING needs MAIL_EDIT_REVIEWED='<mail id or issue of the pass on this diff>' (HOST's condition). Nothing was sent." >&2
        exit 2
    fi
    if [ "$#" -gt "${MAIL_EDIT_MAX:-500}" ]; then
        echo "mail-send: ⛔ REFUSING — $# paths is over the edit-existing cap of ${MAIL_EDIT_MAX:-500}; a larger edit needs CIO's say. Nothing was sent." >&2
        exit 2
    fi
    for f in "$@"; do
        if [ ! -f "$REPO/$f" ] || ! G cat-file -e "${PIPER_MAIL_REMOTE:-origin}/${PIPER_MAIL_BRANCH:-main}:$f" 2>/dev/null; then
            echo "mail-send: ⛔ REFUSING — MAIL_EDIT_EXISTING is for edits to files already on origin/main, and '$f' is new or deleted. Send new mail without it. Nothing was sent." >&2
            exit 2
        fi
    done
    if ! printf '%s %s' "$MAIL_EDIT_EXISTING" "$MAIL_EDIT_REVIEWED" | python3 "$REPO/scripts/check_autoclose_keywords.py" -; then
        echo "mail-send: ⛔ REFUSING — the MAIL_EDIT_EXISTING reason or MAIL_EDIT_REVIEWED failed the commit-message guard (it goes into the commit body). Nothing was sent." >&2
        exit 1
    fi
    EDIT_MODE=1
    # The patch-id of exactly this change (HOST, 01M9F0XM63), zero-context (-U0) so it equals the id of a zero-context
# review copy (12-09: Lead had to recompute by hand because the full-context form differed).
    PATCH_ID=$(G diff -U0 "${PIPER_MAIL_REMOTE:-origin}/${PIPER_MAIL_BRANCH:-main}" -- "$@" | G patch-id --stable | cut -d' ' -f1)
    MSG="$MSG

Mail-Edit-Existing: $(printf '%s' "$MAIL_EDIT_EXISTING" | tr -s '[:space:]' ' ')
Mail-Edit-Reviewed: $(printf '%s' "$MAIL_EDIT_REVIEWED" | tr -s '[:space:]' ' ')
Mail-Edit-Patch-Id: ${PATCH_ID:-unknown}"
    EDIT_LOG="$(G rev-parse --path-format=absolute --git-common-dir 2>/dev/null)/piper-mail-edit.log"
    printf 'ts=%s branch=%s files=%s patch_id=%s reviewed=%s reason=%s\n' "$(date +%Y-%m-%dT%H:%M:%S%z)" "$(G branch --show-current 2>/dev/null)" "$#" "${PATCH_ID:-unknown}" \
        "$(printf '%s' "$MAIL_EDIT_REVIEWED" | tr -s '[:space:]' ' ')" "$(printf '%s' "$MAIL_EDIT_EXISTING" | tr -s '[:space:]' ' ')" >> "$EDIT_LOG" 2>/dev/null || true
    echo "mail-send: edit-existing mode ($# file(s), all on origin/main): stamp, draft-age and v4-route checks skipped; reason in the commit body." >&2
fi

if [ -z "$EDIT_MODE" ]; then
# --- STAMP GUARD at the doorway (xian 2026-10-16, "Yes, date-check seems sound", via Exec): a memo's
# `date:` must be a reading of the clock. 7 of 10 roles wrote guessed times in the week of 10-09; the
# prose rule (duty-cycle-tick v1.50) didn't hold. Blocks a time ahead of now or an HH:Mx form
# >10 min from now; warns on a near HH:Mx, a time >30 min behind, or a past date-only stamp. Only NEW
# memos are checked: a file whose content is already on origin/main (a move to read/) is skipped.
# MAIL_STAMP_CHECK=warn turns blocks into warnings for a memo deliberately stamped another time.
# 10-30 (xian's yes via Exec): write `date: now` and the tool stamps the clock, one reading for the memo and
# every copy; and a stamp ahead of the clock by even a minute is refused (it was 5).
if clone_mode; then
    # stamp-now already ran on the sender's files before the snapshot; judge the snapshot against MAIL.
    (cd "$ROOT" && python3 "$REPO/scripts/stamp_check.py" --mail --repo "$MAIL" "$@"); STAMP_RC=$?
else
(cd "$REPO" && python3 "$REPO/scripts/stamp_check.py" --stamp-now "$@")
(cd "$REPO" && python3 "$REPO/scripts/stamp_check.py" --mail "$@"); STAMP_RC=$?
fi
if [ "$STAMP_RC" -eq 1 ]; then
    echo "mail-send: ⛔ REFUSING — a memo's date: above isn't a clock reading. Run TZ=America/Los_Angeles date, fix the date: line, re-run. Nothing was sent." >&2
    exit 1
elif [ "$STAMP_RC" -ne 0 ]; then
    echo "mail-send: ⚠ the stamp check didn't run (rc $STAMP_RC; is scripts/stamp_check.py present?); dates NOT checked" >&2
fi
# Draft-age warning (10-19 mini retro, Exec's ask): a memo first written over an hour ago, plus the decisions
# logged since. Advisory, never blocks. scripts/draft_births.py has the rule.
DRAFT_AGE=$( (cd "$REPO" && python3 "$REPO/scripts/draft_births.py" check "$@") 2>&1 ) || true
[ -n "$DRAFT_AGE" ] && echo "$DRAFT_AGE" >&2

# v4 route check (CIO 2026-11-11, a refusal since 2026-11-23): a memo whose sender and every recipient
# are mail v4 seats belongs on scripts/mail4.py send. The v3 fallback ended 11-23 (xian's yes, 11-05;
# the v4 review). Exit 2 refuses; any other failure of the check lets the send through.
# PIPER_V3_FALLBACK='<why>' sends anyway when v4 itself is broken.
V4_RC=0
(cd "$ROOT" && python3 "$REPO/scripts/v4_route_hint.py" "$@") || V4_RC=$?
if [ "$V4_RC" -eq 2 ]; then
  exit 2
fi
fi  # end of the new-mail-only checks skipped by MAIL_EDIT_EXISTING

# Gravestoned-recipient guard: mailboxes/pard/ was ruled an orphan by PM 2026-09-12 (only PM team
# members have mailboxes in this repo) — Pard's real inbox is ~/Development/mediajunkie/docs/mail/,
# an external repo this script does not and should not reach into (see
# docs/internal/operations/cross-project-mail-routing.md — cross-repo delivery is a manual `git -C`
# write, same convention already used for Janus/Klatch/Dispatch, not something mail-send.sh
# automates). Added 2026-09-22 after Pard found 106 memos from 8 seats had landed there in the ten
# days since the gravestone — the README was the error message that should have existed; this is
# the actual mechanism, since a README is advisory and this guard isn't.
for f in "$@"; do
    case "$f" in
        mailboxes/pard/*)
            echo "mail-send: ⛔ REFUSING '$f' — mailboxes/pard/ was gravestoned 2026-09-12 (PM ruling:" >&2
            echo "mail-send:    only PM team members have mailboxes in this repo). Pard's real inbox is" >&2
            echo "mail-send:    ~/Development/mediajunkie/docs/mail/ — an external repo. Write there directly" >&2
            echo "mail-send:    with git -C ~/Development/mediajunkie, same convention as Janus/Klatch/Dispatch" >&2
            echo "mail-send:    (see docs/internal/operations/cross-project-mail-routing.md). If pard is only a" >&2
            echo "mail-send:    cc, drop the cc — it does not create a second inbox on the far end." >&2
            exit 2
            ;;
    esac
done

# Retired-recipient guard (R4(a)): PM retired `mailboxes/xian (ceo)/` on 2026-10-03; mail for PM goes
# to exec. Refuses only a NEW file in that inbox (on disk, not on origin/main), so Exec's edits and
# moves of the old files still go through. Built 2026-10-14 when Exec confirmed the soak trigger
# (one alert, 033e6ab679, and one clean unboarded-items scan on the new routing).
# Concept: mailboxes/DIRECTORY.md (the `xian (ceo)` row).
for f in "$@"; do
    case "$f" in
        "mailboxes/xian (ceo)/inbox/"*)
            if [ -f "$ROOT/$f" ] && ! M cat-file -e "${PIPER_MAIL_REMOTE:-origin}/${PIPER_MAIL_BRANCH:-main}:$f" 2>/dev/null; then
                echo "mail-send: ⛔ REFUSING '$f' — PM's mailbox was retired 2026-10-03. Never address" >&2
                echo "mail-send:    or cc PM; send it to exec, with 'decision for xian' (or the ruling or" >&2
                echo "mail-send:    contradiction it is) in the subject (CLAUDE.md, Mail). Nothing was sent." >&2
                exit 2
            fi
            ;;
    esac
done

REMOTE="${PIPER_MAIL_REMOTE:-origin}"
BRANCH="${PIPER_MAIL_BRANCH:-main}"
MAX=6
attempt=0
TMPIDX=""
trap 'rm -f "$TMPIDX"; [ -n "$SNAP" ] && rm -rf "$SNAP"' EXIT INT TERM   # temp-index never leaks — even on SIGINT/SIGTERM (LD review nit 1)
while :; do
    attempt=$((attempt + 1))
    # A fetch can lose a ref-lock race with another seat's fetch of the same clone: retry a bounded number of times (Arch).
    fetched=0
    for _ in 1 2 3; do
        if M fetch "$REMOTE" "$BRANCH" -q; then fetched=1; break; fi
        clone_mode || break
        sleep 1
    done
    [ "$fetched" -eq 1 ] || { echo "mail-send: fetch $REMOTE/$BRANCH failed" >&2; exit 1; }
    base=$(M rev-parse "$REMOTE/$BRANCH" 2>/dev/null) || { echo "mail-send: no $REMOTE/$BRANCH" >&2; exit 1; }

    TMPIDX="$(mktemp "${TMPDIR:-/tmp}/mail-idx.XXXXXX")"
    MIDX="$TMPIDX" M read-tree "$base" || { echo "mail-send: read-tree failed" >&2; exit 1; }

    for f in "$@"; do
        if [ -f "$ROOT/$f" ]; then
            if clone_mode; then hp="$SNAP/$f"; else hp="$f"; fi
            blob=$(M hash-object -w -- "$hp") || { echo "mail-send: hash-object failed: $f" >&2; exit 1; }
            # --- #1731 STALE-BASE GUARD: never push a path whose origin copy moved past local HEAD --
            # Lead, 2026-09-25, sandbox-reproduced (PPM's 09-09 finding, mechanism found): after a
            # successful send the #1310 reconcile below returns a TRACKED path to local HEAD — the
            # PRE-send content — so until the caller merges, the worktree lies about that path. A
            # same-fire re-edit is then made on stale content and the next send pushes it as
            # authoritative: the first send's lines silently vanish from origin (repro: send v1+L2,
            # append L3 locally → origin ends at v1+L3, L2 gone), and a plain re-pass of the path
            # pushes HEAD's old blob over the newer one (PPM's "unchanged from before the call" —
            # a revert, not a no-op). Every step reports ✓; the #1840 intent check can't see it
            # (present→present, blob matches the worktree). The same shape also covers another
            # agent having changed the path on origin since this clone's HEAD.
            # The discriminator is exact: base:f differs from HEAD:f (origin moved past what this
            # clone knows) AND the worktree copy is not already origin's content. Refuse: the fix
            # is one `git merge origin/main`, which brings the newer content into the worktree so
            # the edit can be redone on top of it. A false refusal costs a merge; a false push
            # silently destroys another send's content.
            base_blob=$(M rev-parse -q --verify "$base:$f" 2>/dev/null || true)
            # Clone mode: the sender's worktree carries no tracked copy, so any other content on MAIL's
            # origin/main is refused (Arch and HOST, 12-24); the same content is the no-op below.
            if clone_mode && [ -n "$base_blob" ] && [ "$base_blob" != "$blob" ]; then
                echo "mail-send: ⛔ REFUSING to push '$f' — the mail repo's $REMOTE/$BRANCH already has a different file at" >&2
                echo "mail-send:    this path. Mail is new files: rename yours. Nothing was pushed." >&2
                exit 1
            fi
            head_blob=$(M rev-parse -q --verify "HEAD:$f" 2>/dev/null || true)
            if ! clone_mode && [ -n "$base_blob" ] && [ "$base_blob" != "$head_blob" ] && [ "$base_blob" != "$blob" ]; then
                echo "mail-send: ⛔ REFUSING to push '$f' — $REMOTE/$BRANCH has a version of it that your local HEAD" >&2
                echo "mail-send:    does not (a prior send this fire, or another agent's push). Pushing your copy would" >&2
                echo "mail-send:    silently overwrite that newer content (#1731). Run 'git merge $REMOTE/$BRANCH' first," >&2
                echo "mail-send:    re-apply your edit on top of the merged file, then re-run. Nothing was pushed." >&2
                exit 1
            fi
            MIDX="$TMPIDX" M update-index --add --cacheinfo "100644,$blob,$f" \
                || { echo "mail-send: update-index --add failed: $f" >&2; exit 1; }
        else
            # --- #1746 GUARD: absent-in-worktree is NOT always "the caller wants this deleted" ----
            # CIO, 2026-09-16: a 21-file rename split across two calls deleted 21 memos from
            # origin/main for a whole push cycle. Mechanism: call 1 added them to origin, then the
            # #1310 reconcile below `rm -f`'d those same paths from the worktree (correctly — they
            # were not in local HEAD yet). Call 2 then found them absent, read that as a deletion,
            # and force-removed them from the tree it pushed. Nothing failed; every step did exactly
            # what it was told.
            #
            # The discriminator is LOCAL HEAD, and it is exact:
            #   genuine delete  → the path IS in local HEAD (this clone knows the file; the caller
            #                     removed it on purpose). Proceed.
            #   reconcile residue → the path is NOT in local HEAD, is absent from the worktree, and
            #                     EXISTS on the remote base. That is only reachable by the sequence
            #                     above. Refuse: deleting it destroys content this clone never had.
            #
            # This is the same rule the whole fleet has been relearning all month — an absence in a
            # convenient local surface is not an absence in the world — applied where it can delete
            # someone else's mail. Refuse rather than warn: the failure is silent and the recovery
            # costs a revert, so a false refusal is far cheaper than a false deletion.
            if ! M cat-file -e "HEAD:$f" 2>/dev/null && M cat-file -e "$base:$f" 2>/dev/null; then
                echo "mail-send: ⛔ REFUSING to delete '$f' — it exists on $REMOTE/$BRANCH, is absent from this" >&2
                echo "mail-send:    worktree, and is NOT in local HEAD. That is the #1746 signature: a prior" >&2
                echo "mail-send:    send added it and this script's own reconcile removed the local copy." >&2
                echo "mail-send:    If you are splitting a rename across calls, pass BOTH halves in ONE call." >&2
                echo "mail-send:    If you genuinely mean to delete it, 'git merge $REMOTE/$BRANCH' first so the" >&2
                echo "mail-send:    file is in your HEAD, then remove it — the delete will be intentional and visible." >&2
                exit 1
            fi
            MIDX="$TMPIDX" M update-index --force-remove "$f" \
                || { echo "mail-send: update-index --force-remove failed: $f" >&2; exit 1; }
        fi
    done

    tree=$(MIDX="$TMPIDX" M write-tree) || { echo "mail-send: write-tree failed" >&2; exit 1; }
    rm -f "$TMPIDX"   # prompt per-iteration cleanup; the EXIT/INT/TERM trap is the signal/error backstop

    # --- #1840 INTENT CHECK: the tree about to be pushed must match what the caller MEANT ---------
    # Lead, 2026-09-20: an 8-memo triage batch pushed its read/ additions and NONE of its inbox
    # deletions, and reported success — every other agent saw 8 read memos as unread for ~9 h.
    # `update-index --force-remove` on a path that is in NEITHER the worktree NOR the base tree is
    # a silent no-op (a misspelled or already-moved inbox path "deletes" nothing and says nothing),
    # and a present path that hashes to the blob already on origin is likewise invisible. So,
    # before pushing, assert each passed path's state on the tree we built against its state in
    # the worktree — present→present (same blob), absent→was-present-on-base-and-now-gone. A path
    # the caller named that changes nothing is refused, not warned: the failure it prevents is
    # self-concealing (the sender sees success), and a false refusal costs one re-run.
    intent_bad=""
    for f in "$@"; do
        if [ -f "$ROOT/$f" ]; then
            if clone_mode; then hp="$SNAP/$f"; else hp="$f"; fi
            want=$(M hash-object -- "$hp")
            have=$(M rev-parse -q --verify "$tree:$f" 2>/dev/null || true)
            [ "$have" = "$want" ] || intent_bad="${intent_bad}  present in worktree but NOT in the tree to push: $f"$'\n'
        else
            if ! M cat-file -e "$base:$f" 2>/dev/null; then
                intent_bad="${intent_bad}  absent in worktree and NOT on $REMOTE/$BRANCH either — nothing to delete (misspelled? already moved?): $f"$'\n'
            elif M cat-file -e "$tree:$f" 2>/dev/null; then
                intent_bad="${intent_bad}  absent in worktree but STILL in the tree to push: $f"$'\n'
            fi
        fi
    done
    if [ -n "$intent_bad" ]; then
        echo "mail-send: ⛔ REFUSING to push — the tree does not match your intent for these paths (#1840):" >&2
        printf '%s' "$intent_bad" >&2
        echo "mail-send:    Fix the path(s) (a deletion must name a file that IS on $REMOTE/$BRANCH; a move needs" >&2
        echo "mail-send:    BOTH halves) and re-run. Nothing was pushed." >&2
        exit 1
    fi

    # No-op guard: identical tree → the paths already match origin; nothing to send.
    if [ "$tree" = "$(M rev-parse "$base^{tree}")" ]; then
        echo "mail-send: nothing to send — these paths already match $REMOTE/$BRANCH (already delivered, or a duplicate a concurrent send already landed)"; exit 0
    fi

    # commit-tree uses the agent's configured git identity (user.name/email) — all our agents have it set.
    # Attribution trailers, derived from the session, never typed (10-30); none derivable means none added.
    TRAILERS=$("$REPO/scripts/session_trailers.sh" 2>/dev/null || true)
    commit=$(M commit-tree "$tree" -p "$base" -m "$MSG" ${TRAILERS:+-m "$TRAILERS"}) || { echo "mail-send: commit-tree failed" >&2; exit 1; }
    if PUSH_ERR=$(M push "$REMOTE" "$commit:refs/heads/$BRANCH" 2>&1 >/dev/null); then
        echo "mail-send v3: pushed ${commit:0:9} → $REMOTE/$BRANCH ✓ (attempt $attempt)"
        # --- #1310: self-reconcile the worktree residue ------------------------------------------
        # The just-sent paths now live on origin/main but still sit uncommitted in THIS worktree
        # (new files = untracked; moved/modified = working-tree changes). A later `git merge` then
        # collides ("untracked files would be overwritten" / "local changes would be overwritten").
        # Fix: return ONLY these exact paths to their HEAD state so the next merge is collision-free.
        # SURGICAL by construction — operates strictly on "$@" (paths the caller passed for THIS send,
        # written seconds ago), never a broad `checkout -- .` / `reset --hard` (HARD RULE). Best-effort:
        # the push already succeeded, so reconcile errors only warn — they never fail the send.
        reconcile_failed=""
        if clone_mode; then
            # The sender's copy is an ignored file in its own worktree, and origin/main now holds it: delete it (CIO's answer to Arch, 12-24).
            # Only if it still holds what was pushed (Arch, 01MANA3AA1): a file changed after the snapshot
            # exists nowhere else, so it is kept and named.
            for f in "$@"; do
                pushed=$(M rev-parse -q --verify "$tree:$f" 2>/dev/null || true)
                ondisk=$(M hash-object -- "$SRC/$f" 2>/dev/null || true)
                if [ -n "$pushed" ] && [ "$pushed" = "$ondisk" ]; then
                    err=$(rm -f "$SRC/$f" 2>&1) || reconcile_failed="${reconcile_failed}${f}: ${err}"$'\n'
                else
                    echo "mail-send: WARNING — kept '$f': it changed after it was read for this send, so the pushed copy is the earlier one. Send the new version under a new name if it matters." >&2
                fi
            done
        fi
        for f in "$@"; do
            clone_mode && break
            # #1374: reset this path's INDEX entry to HEAD before touching the worktree.
            # A same-invocation staged rename (`git mv inbox/X read/X` before calling this
            # script) broke BOTH branches below without this: the source half's ref-less
            # `checkout -- f` restored from the INDEX (which the mv had already emptied →
            # silent no-op), and the destination half got rm'd from disk while the index
            # still claimed it — so the eventual merge saw index == incoming tree, never
            # rewrote the file, and the memo ended up at NEITHER path (3-for-3 on every
            # triage-move send). Still surgical: strictly per-path, never a broad reset.
            G reset -q HEAD -- "$f" 2>/dev/null
            if G cat-file -e "HEAD:$f" 2>/dev/null; then
                # tracked in HEAD → restore HEAD's version FROM HEAD explicitly (undo this
                # send's modify/delete); the eventual merge re-applies the change cleanly.
                err=$(G checkout HEAD -- "$f" 2>&1) || reconcile_failed="${reconcile_failed}${f}: ${err}"$'\n'
            else
                # not in HEAD (purely-new file, or a rename's destination) → drop the local
                # copy; with its index entry cleared above, the eventual merge re-creates it
                # as a tracked file cleanly.
                err=$(rm -f "$REPO/$f" 2>&1) || reconcile_failed="${reconcile_failed}${f}: ${err}"$'\n'
            fi
        done
        if [ -z "$reconcile_failed" ]; then
            echo "mail-send: worktree residue reconciled — a later 'git merge $REMOTE/$BRANCH' is now clean (#1310)"
        else
            echo "mail-send: warning — reconcile failed for one or more paths (mail was sent OK); fix these by hand before your next merge:" >&2
            echo "$reconcile_failed" | sed 's/^/mail-send:   /' >&2
        fi

        # --- Lead's 2026-08-26 suggestion: warn on a half-pushed inbox->read move ------------------
        # A caller who triages inbox/X -> read/X locally but only passes read/X here silently
        # strands the inbox/ original on main — invisible to everyone else, whose mail loop polls
        # `ls inbox/`. This is a DIFFERENT failure than #1296 below: it survives a fully-clean local
        # working tree (nothing "dirty" to flag) if the inbox/ deletion was never staged at all, and
        # it's checked against the TREE JUST PUSHED, not local git status. Incident: Lead's own seat
        # ran this exact gap for weeks — "inbox zero" was true locally and false on origin/main,
        # found only by accident. Warn, don't block (a one-sided read/ push is sometimes legitimate).
        for f in "$@"; do
            case "$f" in
                mailboxes/*/read/*)
                    role="${f#mailboxes/}"; role="${role%%/*}"
                    name="${f#mailboxes/*/read/}"
                    # #1825 (CXO, 2026-09-19): MANIFEST.md is a per-directory INDEX, not a movable
                    # memo — it legitimately and permanently exists in both inbox/ and read/ at once
                    # (regenerate-mailbox-manifests.py writes only the manifest whose content
                    # changed, so a well-drained inbox/ manifest with nothing to update is the
                    # NORMAL end state, not evidence of a stranded half-move). Skip the sibling-pairing
                    # check entirely for this basename; every other memo still pairs as before.
                    [ "$name" = "MANIFEST.md" ] && continue
                    sib="mailboxes/$role/inbox/$name"
                    # Docs 2026-08-26 false-positive, same-day report with evidence: checking only
                    # "does sib exist in $tree" can't distinguish "caller forgot to pass sib" (real
                    # strand) from "caller DID pass sib, but its content already matched origin/main
                    # so write-tree produced no delta for that path" (nothing wrong — the tree looks
                    # unchanged either way). Fix: only warn if sib was NOT itself one of "$@" — if the
                    # caller explicitly named it, they handled it, whether or not it changed the tree.
                    sib_passed=0
                    for g in "$@"; do [ "$g" = "$sib" ] && sib_passed=1 && break; done
                    if [ "$sib_passed" -eq 0 ] && M cat-file -e "$tree:$sib" 2>/dev/null; then
                        # Alarm restated as the LAST line, not just the first (Lead 2026-08-26,
                        # with reproduced evidence): a habitual `| tail -1` on this script's output
                        # is what let the original incident hide for weeks — the last line of the
                        # ORIGINAL ordering was the innocuous fix instruction, not the alarm. Any
                        # tail-truncated consumer (a human skimming, a pipe, a log preview) now sees
                        # the alarm regardless of where it stops reading.
                        echo "mail-send: WARNING — $f was pushed but $sib is STILL on $REMOTE/$BRANCH and wasn't part of this send" >&2
                        echo "mail-send:   a half-pushed move leaves the memo unread for everyone else — pass both paths" >&2
                        echo "mail-send: ⚠️  $sib STRANDED on $REMOTE/$BRANCH — resend it" >&2
                    fi
                    ;;
            esac
        done

        # --- #1296: flag OTHER dirty mailbox paths this send didn't touch --------------------------
        # Residue also comes from paths written during the same mail-loop but never passed to
        # mail-send (e.g. your own MANIFEST.md regen alongside a triage move). Reconcile above is
        # deliberately scoped to "$@" only (HARD RULE — no broad checkout/reset), so it can't know
        # about those. DETECTION ONLY: never touches a path outside "$@"; just stops the leftover
        # from going silent.
        other_dirty=""
        while IFS= read -r line; do
            [ -z "$line" ] && continue
            p="${line:3}"
            skip=0
            for f in "$@"; do [ "$f" = "$p" ] && skip=1 && break; done
            [ "$skip" -eq 0 ] && other_dirty="${other_dirty}${p}"$'\n'
        done <<< "$(clone_mode || G status --porcelain -- mailboxes 2>/dev/null)"
        if [ -n "$other_dirty" ]; then
            # Alarm restated as the LAST line here too (Lead 2026-08-26): this exact NOTE fired on
            # every one of Lead's incident sends for weeks and was never seen, because the original
            # last line was a parenthetical suggestion, not an alarm — a `| tail -1` habit read that
            # single innocuous line as "nothing to worry about." Root-caused with reproduced evidence,
            # not assumed. Ending on the count + a visible marker survives truncation to any tail.
            n_dirty=$(printf '%s\n' "$other_dirty" | grep -c .)
            echo "mail-send: NOTE — other mailbox path(s) have uncommitted changes this send didn't include:" >&2
            echo "$other_dirty" | sed 's/^/mail-send:   /' >&2
            echo "mail-send:   if they belong to this mail-loop (e.g. a MANIFEST regen), send them in a follow-up mail-send call" >&2
            echo "mail-send: ⚠️  ${n_dirty} mailbox path(s) left behind — see above" >&2
        fi

        # --- #1716: warn when a named to:/cc: recipient has no matching inbox/ delivery -----------
        # CXO's finding, two independent instances (Arch's own 08-30 self-audit found three of
        # their own sends under-delivered; HOST caught a 09-01 case via `git log --all`, zero
        # commits, not even transient). Neither agent was careless — that's the tell it's
        # structural: a memo's `to:`/`cc:` header is a claim about delivery this script never
        # reads. It takes explicit paths; the frontmatter is prose. Nothing connects them, so they
        # silently disagree — and the failure mode is the bad one: the sender's sent/ copy shows a
        # header naming the recipient, so BOTH ends believe it happened. Advisory only, like every
        # other check in this family — mail-send.sh must never become a reason mail doesn't go out.
        # Checks against mailboxes/DIRECTORY.md-documented slugs (a real `mailboxes/<slug>/`
        # directory existing is the cheap proxy for "this is a real recipient," avoiding false
        # positives on garbled or non-slug header text).
        #
        # Reads content via `git cat-file -p "$tree:$f"`, NOT the worktree file — the #1310
        # reconcile above already ran and deletes just-sent NEW files from the worktree (they're
        # untracked-before, so "reset to HEAD state" means removing them), so `$REPO/$f` is
        # already gone for exactly the memos this check needs to read. The pushed tree object is
        # the one thing guaranteed to still hold the content that actually shipped.
        #
        # Only scans `*/sent/*` paths — NOT inbox/ or read/ — found live in testing: an ordinary
        # inbox→read triage move (archiving mail you already received) passes those same paths
        # through mail-send.sh, and that memo's to:/cc: header describes ITS ORIGINAL send, which
        # this call has nothing to do with. Scanning inbox/read fired this warning on every single
        # triage move in the cohort's own mail loop — the exact cry-wolf failure this file's own
        # sign-off-checklist history warns about (a mandatory check people learn to skim once it's
        # wrong often enough). `sent/` is written ONLY by the sender actually composing a new send
        # (the cohort convention: "write the memo + cc copies + sent mirror" — CLAUDE.md's mailbox
        # workflow section), so its presence in "$@" is the correct signal "this call is a send,"
        # not "this call moved a file that happens to live in a mailbox." Trade-off: a send that
        # skips writing its own sent/ mirror won't be checked — accepted, since every real instance
        # of this bug (Arch 08-30, HOST 09-01) included one, and false negatives are the safe side
        # for an advisory check.
        checked_basenames=""
        for f in "$@"; do
            case "$f" in mailboxes/*/sent/*) ;; *) continue ;; esac
            M cat-file -e "$tree:$f" 2>/dev/null || continue
            bn="$(basename "$f")"
            case "$'\n'$checked_basenames$'\n'" in *$'\n'"$bn"$'\n'*) continue ;; esac
            checked_basenames="${checked_basenames}${bn}"$'\n'

            recipients="$(M cat-file -p "$tree:$f" 2>/dev/null | awk '
                NR==1 && /^---[[:space:]]*$/ { infm=1; next }
                infm && /^---[[:space:]]*$/ { exit }
                infm && /^to:[[:space:]]*/ { sub(/^to:[[:space:]]*/, ""); print }
                infm && /^cc:[[:space:]]*/ { sub(/^cc:[[:space:]]*/, ""); print }
            ')"
            [ -z "$recipients" ] && continue

            # `recipients` holds one line per matched header (to: and cc: print separately) —
            # each line is itself comma-separated. `read -ra` only ever consumes ONE line from
            # a here-string, so a naive single read here silently drops every line but the
            # first (caught in testing: a to:+cc: capture dropped the whole cc: line).
            while IFS= read -r line; do
                [ -z "$line" ] && continue
                IFS=',' read -ra tokens <<<"$line"
                for tok in "${tokens[@]}"; do
                    # Lowercased deliberately: on macOS (every Amber seat) the filesystem is
                    # case-INsensitive, so the `[ -d mailboxes/$slug ]` guard below returns true
                    # for a header-cased 'CIO'/'CXO'/'Pard' — but the `[ "$g" = "$expected" ]`
                    # comparison two lines down is bash string equality, which is case-SENSITIVE.
                    # A correctly-delivered memo to mailboxes/cio/ therefore warned that cio was
                    # omitted. Fired 4x on 2 correct sends (Web, 2026-09-19) before being traced.
                    # Every real mailbox dir is lowercase (verified against origin/main), so
                    # normalizing here makes the guard and the comparison agree.
                    slug="$(printf '%s' "$tok" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"//' -e 's/"$//' | tr '[:upper:]' '[:lower:]')"
                    [ -z "$slug" ] && continue
                    if clone_mode; then M cat-file -e "$tree:mailboxes/$slug" 2>/dev/null || continue
                    else [ -d "$REPO/mailboxes/$slug" ] || continue; fi
                    expected="mailboxes/$slug/inbox/$bn"
                    found=0
                    for g in "$@"; do [ "$g" = "$expected" ] && found=1 && break; done
                    if [ "$found" -eq 0 ]; then
                        echo "mail-send: WARNING — '$bn' names '$slug' in to:/cc: but $expected wasn't part of this send" >&2
                        echo "mail-send:   the header and the delivery can silently disagree (#1716) — pass that path too if the recipient should get it" >&2
                    fi
                done
            done <<<"$recipients"
        done

        # --- reply-to: advisory (xian's baseline mail field, 2026-10-08) --------------------------
        # Every memo's frontmatter carries `reply-to: <repo>:<path>` so a replier knows where the
        # answer lands without consulting a routing table. Standard:
        # ~/Development/designinproduct/docs/conventions/mail-frontmatter.md. Same scoping as #1716
        # (sent/ mirrors only, so inbox->read triage moves never trigger it) and advisory only: it
        # warns, never blocks, because a missing field is a lookup the replier can still do.
        for f in "$@"; do
            case "$f" in mailboxes/*/sent/*) ;; *) continue ;; esac
            case "$(basename "$f")" in MANIFEST.md) continue ;; esac
            M cat-file -e "$tree:$f" 2>/dev/null || continue
            has_rt="$(M cat-file -p "$tree:$f" 2>/dev/null | awk '
                NR==1 && /^---[[:space:]]*$/ { infm=1; next }
                !infm { print "nofm"; exit }
                infm && /^---[[:space:]]*$/ { print (found ? "yes" : "no"); exit }
                infm && /^reply-to:[[:space:]]*[^[:space:]]/ { found=1 }
            ')"
            if [ "$has_rt" = "no" ]; then
                echo "mail-send: WARNING — '$(basename "$f")' has no reply-to: in its frontmatter" >&2
                echo "mail-send:   add reply-to: <repo>:<path> (yours is in mailboxes/DIRECTORY.md) so the reply knows where to land; see designinproduct/docs/conventions/mail-frontmatter.md" >&2
            fi
        done

        # --- #7m: warn when a filename's date stamp disagrees with its own frontmatter date: -----
        # Exec's finding, real instance: CIO's own Ship #059 filename
        # (workstream-059-cio-2026-08-28.md) carried #058's date stamp — copy-the-previous-report-
        # as-template, rewrite the body, and the filename's date segment survives untouched since
        # nothing ever re-reads it. Nearly caused a wrong "9 of 10 filed" report to PM (a `059`-
        # named file stamped a week stale reads exactly like leftover debris). Textbook bolt-on
        # per CIO's own chokepoint framing: costs the writer nothing to get wrong, all cost lands
        # on a later reader who can't tell current-but-mislabeled from genuinely stale.
        #
        # Checks EVERY path in "$@" (not scoped to sent/ like #1716) — this is about a file's own
        # self-consistency, not about delivery, so a later inbox->read triage move re-checking an
        # already-correct file is a no-op, not a false positive (the file's content doesn't change
        # on a move). Only fires when a file's basename contains a YYYY-MM-DD segment AND its own
        # frontmatter declares a `date:` field — silent on any file lacking either, since this
        # checks self-consistency, not imposes a convention nothing asked for.
        for f in "$@"; do
            case "$f" in mailboxes/*) ;; *) continue ;; esac
            bn="$(basename "$f")"
            fn_date="$(printf '%s' "$bn" | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' | tail -1)"
            [ -z "$fn_date" ] && continue
            M cat-file -e "$tree:$f" 2>/dev/null || continue
            fm_date="$(M cat-file -p "$tree:$f" 2>/dev/null | awk '
                NR==1 && /^---[[:space:]]*$/ { infm=1; next }
                infm && /^---[[:space:]]*$/ { exit }
                infm && /^date:[[:space:]]*/ { sub(/^date:[[:space:]]*/, ""); print; exit }
            ' | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' | head -1)"
            [ -z "$fm_date" ] && continue
            if [ "$fn_date" != "$fm_date" ]; then
                echo "mail-send: WARNING — '$bn' filename says $fn_date but its own frontmatter date: says $fm_date (#7m)" >&2
                echo "mail-send:   a mismatched filename date reads as stale debris to anyone who doesn't open the file — rename before sending if this wasn't intentional" >&2
            fi
        done

        # --- CXO/HOST's 2026-08-28 relocation: check refresh-trigger promises AT the trigger ------
        # HOST's diff-checker (#1296-adjacent, shipped 08-26) caught "edited content, forgot to bump
        # last_updated" — but it lapsed a 4th time anyway, because the real failure is upstream of
        # any edit: nothing connects "I filed a workstream review" to "my portfolio doc promises to
        # refresh on exactly that event." CXO's relocation: hook the check to the moment the trigger
        # ARTIFACT is created, which is exactly a mail-send.sh call. PURE ADVISORY — this must never
        # slow or fail a send that matches nothing (the overwhelming majority); silent on no-match,
        # by design of check-refresh-promises.py's own --trigger-sent mode.
        CHECKREF="$REPO/scripts/check-refresh-promises.py"
        if [ -f "$CHECKREF" ]; then
            for f in "$@"; do
                python3 "$CHECKREF" --trigger-sent "$f" 2>/dev/null
            done
        fi
        # ----------------------------------------------------------------------------------------
        # Repeat the draft-age warning last, where a `| tail` still shows it (10-19).
        if printf '%s' "$DRAFT_AGE" | grep -q "draft-age WARN"; then
            echo "mail-send: ⚠ sent a memo first written over an hour ago; re-read it (draft-age lines above), and send a correction if it's stale" >&2
        fi
        exit 0
    fi

    # An auth refusal is not contention (10-30 and 10-31: an expired ghmint token was reported as
    # "persistent contention" after 6 rebuilds). Say what it is and stop; rebuilding can't fix it.
    if printf '%s' "$PUSH_ERR" | grep -qiE 'Invalid username or token|Authentication failed|could not read Username|returned error: 403'; then
        echo "mail-send: push refused by AUTHENTICATION, not contention — nothing was sent:" >&2
        printf '%s\n' "$PUSH_ERR" | grep -iE 'invalid|auth|username|403' | head -2 | sed 's/^/  /' >&2
        echo "mail-send: on Amber this is an expired GitHub App token (ghmint). Wait for the next mint (the token file's mtime changes), then resend the same command. Never substitute a credential." >&2
        exit 1
    fi
    if [ "$attempt" -ge "$MAX" ]; then
        echo "mail-send: push rejected after $MAX attempts (persistent contention on $REMOTE/$BRANCH) — retry shortly" >&2
        printf '%s\n' "$PUSH_ERR" | tail -2 | sed 's/^/  last push said: /' >&2
        exit 1
    fi
    echo "mail-send: non-fast-forward (another agent pushed first) — rebuilding on the new tip (attempt $attempt)" >&2
done
