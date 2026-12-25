#!/usr/bin/env bash
# ship-kickoff.sh — send the weekly Ship workstream-review kickoff without anyone remembering to.
#
# Why: the kickoff lived in Exec's standing items and habits, and was missed two Fridays running
# (#064, #065). xian 2026-10-16: make it automatic. Exec's every-fire command runs
#     scripts/ship-kickoff.sh --if-due
# before the heartbeat, so the first fire on Friday sends it.
#
# Rules:
#   - Window: Fri → Thu, the week that closed before the most recent Friday (Pacific).
#   - Ship number: #065 is the window 2026-10-09 → 10-15; +1 per week after.
#   - Due: Friday, Saturday or Sunday (Pacific) and no kickoff for that Ship already sent: a v4 message
#     from exec whose subject starts "Ship #NNN workstream review" (since 2026-11-23), or a v3 file in
#     mailboxes/exec/sent/ (#065 to #070). Mon–Thu it does nothing. Idempotent: a second run finds it and exits.
#   - Sends on mail v4 (scripts/mail4.py). v3 ended 2026-11-23 (CIO's v4 review, finding 2).
#   - Sends to every leadership role. Exec adds the week's context by hand as a follow-up.
#
# Usage:
#   scripts/ship-kickoff.sh --if-due                 # normal: send if due, else silent
#   scripts/ship-kickoff.sh --dry-run [--date D]     # print what would be sent (D = YYYY-MM-DD, Pacific)
set -euo pipefail

MODE=""; TODAY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --if-due) MODE=send ;;
    --dry-run) MODE=dry ;;
    --date) TODAY="$2"; shift ;;
    *) echo "usage: $0 --if-due | --dry-run [--date YYYY-MM-DD]" >&2; exit 2 ;;
  esac
  shift
done
[ -n "$MODE" ] || { echo "usage: $0 --if-due | --dry-run [--date YYYY-MM-DD]" >&2; exit 2; }
[ "$MODE" = dry ] || [ -z "$TODAY" ] || { echo "--date is for --dry-run only" >&2; exit 2; }

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
[ -n "$TODAY" ] || TODAY="$(TZ=America/Los_Angeles date +%Y-%m-%d)"

read -r SHIP WSTART WEND FRIDAY DOW < <(python3 - "$TODAY" <<'EOF'
import sys, datetime as dt
d = dt.date.fromisoformat(sys.argv[1])
fri = d - dt.timedelta(days=(d.weekday() - 4) % 7)        # most recent Friday, today included
ship = 65 + (fri - dt.date(2026, 10, 16)).days // 7
print(f"{ship:03d}", (fri - dt.timedelta(days=7)).isoformat(), (fri - dt.timedelta(days=1)).isoformat(),
      fri.isoformat(), d.weekday())
EOF
)

ROLES="arch cio cxo comms docs host lead pa ppm web"

# The cycle's status line, printed on every fire Fri → Wed once the kickoff is out (xian 2026-10-23,
# after Exec skipped the skill's synthesis step for #066 and went straight to a draft). It reads the
# files that define each step, so it cannot drift from what has actually happened, and it names the
# next step and the skill that runs it. Steps (draft-weekly-ship skill, process guide's ten steps):
#   reviews 9/9 → synthesis (Step 2c) → discussed with xian (step 7) → draft (step 8) → published.
# The synthesis lives at docs/internal/planning/comms/ship-reviews/ship-NNN-week-review.html and
# carries `<!-- discussed: YYYY-MM-DD -->` once xian has discussed it.
ship_status() {
  python3 - "$SHIP" "$ROLES" <<'EOF'
import sys, subprocess, csv, glob, os, re
ship, roles = sys.argv[1], sys.argv[2].split()
roles = [r for r in roles if r != "docs"]   # Docs gets the kickoff but files no review (PM 2026-05-03)
# v3 files (2600 step 5): the public repo's origin/main, as before, joined with mailbox_root.py --tree,
# which reads wherever the mail lives (this worktree before the cutover, the mail repo's origin/main
# after). Before the cutover the two agree; after it the public tree has no mailboxes/. A failed
# mail read is named in the status line, never read as no reviews.
mail_unmeasured = []
def tree(path):
    out = set(subprocess.run(["git", "ls-tree", "-r", "-z", "--name-only", "origin/main", path],
                             capture_output=True, text=True).stdout.split("\0"))
    r = subprocess.run(["python3", "scripts/mailbox_root.py", "--tree", path, "-z"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        out |= {f"{path}/{n}" for n in r.stdout.split("\0") if n}
    elif r.returncode != 5:
        mail_unmeasured.append(f"{path} (exit {r.returncode})")
    return sorted(n for n in out if n)
files = tree("mailboxes/exec/inbox") + tree("mailboxes/exec/read")
filed = {r for r in roles for f in files if os.path.basename(f).startswith(f"workstream-{ship}-{r}-")}
# Mail v4 (the default for every seat since 2026-11-09): a review sent with mail4.py is a message in the
# piper-morgan-mail clone, not a file under mailboxes/. Count a role as filed when a message from it has
# a subject naming this Ship and "workstream" (2026-11-17: #069 showed 7/9 with CXO's and HOST's v4
# reviews uncounted). Read-only, from the clone's origin/main; if the clone is absent the file count stands.
def v4_filed():
    repo = os.environ.get("PIPER_MAIL4_REPO") or os.path.expanduser("~/Development/piper-morgan-mail")
    if not os.path.isdir(os.path.join(repo, ".git")):
        return set()
    subprocess.run(["git", "-C", repo, "fetch", "-q", "origin", "main"], capture_output=True)
    hits = subprocess.run(["git", "-C", repo, "grep", "-l", "-i", "-E",
                           rf"^subject:.*(workstream.*{ship}|{ship}.*workstream)", "origin/main", "--", "messages"],
                          capture_output=True, text=True).stdout.split()
    got = set()
    for h in hits:
        head = subprocess.run(["git", "-C", repo, "show", h], capture_output=True, text=True).stdout.split("\n---", 2)[0]
        m = re.search(r"^from:\s*(\S+)", head, re.M)
        if m and m.group(1) in roles:
            got.add(m.group(1))
    return got
filed = sorted(filed | v4_filed())
missing = [r for r in roles if r not in filed]
syn = f"docs/internal/planning/comms/ship-reviews/ship-{ship}-week-review.html"
has_syn = os.path.exists(syn)
discussed = has_syn and re.search(r"<!-- discussed: \d{4}-\d{2}-\d{2} -->", open(syn).read())
drafts = glob.glob(f"docs/public/comms/drafts/weekly-ship-{ship}-draft-*.md") + \
         glob.glob(f"docs/public/comms/drafts/published/weekly-ship-{ship}-*.md")
status = ""
for row in csv.DictReader(open("docs/internal/planning/comms/editorial-calendar.csv")):
    if row.get("title", "").startswith(f"Weekly Ship #{ship}"):
        status = row.get("status", "")
parts = [f"reviews {len(filed)}/{len(roles)}",
         f"synthesis: {'discussed' if discussed else ('written, not yet discussed' if has_syn else 'none')}",
         f"draft: {'yes' if drafts else 'none'}", f"calendar: {status or '?'}"]
if mail_unmeasured:
    parts.append("v3 mail not measured: " + ", ".join(mail_unmeasured) + " (the review count may be low)")
if missing:
    nxt = f"wait for reviews; missing: {', '.join(missing)} (nudge after Saturday midday)"
elif not has_syn:
    nxt = "INVOKE the draft-weekly-ship skill, Step 2c: write the synthesis for xian. No draft before it."
    if drafts:
        nxt = "A DRAFT EXISTS WITH NO SYNTHESIS (the skill was skipped). " + nxt
elif not discussed:
    nxt = "discuss the synthesis with xian (rollup card, notify Janus). No draft until he has."
    if drafts:
        nxt += " A draft already exists ahead of the discussion: hold it, and rebuild it from the discussion."
elif not drafts:
    nxt = "INVOKE the draft-weekly-ship skill, step 8: draft from the discussion, calendar row in the same commit."
elif status in ("distributed", "published"):
    nxt = "done."
else:
    # xian 2026-11-17 (decisions.log 20:26): the Ship moves to Tuesday from #070; #069 stays Wednesday.
    day = "Tuesday" if int(ship) >= 70 else "Wednesday"
    nxt = f"xian's first look (he gates the Comms handoff), then Comms review; publish {day}."
print(f"ship-status #{ship}: " + " · ".join(parts) + f" · NEXT: {nxt}")
EOF
}

# Due only Fri (4), Sat (5), Sun (6). Mon (0) to Wed (2) print the status line only. Thu is silent.
if [ "$MODE" = send ] && [ "$DOW" -eq 3 ]; then exit 0; fi

# Already sent? Check origin/main (the record other seats see) and the local tree. No `grep -q` in a
# pipe: under pipefail its early exit SIGPIPEs the producer and the test reads false (sent a
# duplicate #065 on 2026-10-16, the first live run).
git fetch -q origin main 2>/dev/null || true
SENT_ORIGIN="$(git ls-tree --name-only origin/main mailboxes/exec/sent/ | grep -c -- "-ship-${SHIP}-workstream-review" || true)"
# The local tree's copy, through mailbox_root.py (2600 step 5): either mailbox mode. The kickoff goes on
# v4 (below), so this v3 check is a backstop; a failed read says so and the v4 check stands.
SENT_RC=0; SENT_TREE="$(python3 scripts/mailbox_root.py --tree mailboxes/exec/sent 2>/dev/null)" || SENT_RC=$?
if [ "$SENT_RC" -eq 0 ]; then
  SENT_LOCAL="$(printf '%s\n' "$SENT_TREE" | grep -c -- "-ship-${SHIP}-workstream-review" || true)"
else
  SENT_LOCAL=0
  [ "$SENT_RC" -eq 5 ] || echo "ship-kickoff: exec's v3 sent mail not measured (mailbox_root.py exit $SENT_RC); the v4 check stands" >&2
fi
# v4: a message from exec in the mail clone whose subject starts with this Ship's kickoff subject.
MAIL4_REPO="${PIPER_MAIL4_REPO:-$HOME/Development/piper-morgan-mail}"
v4_kickoff_sent() {
  [ -d "$MAIL4_REPO/.git" ] || { echo 0; return; }
  git -C "$MAIL4_REPO" fetch -q origin main 2>/dev/null || true
  local n=0 f
  for f in $(git -C "$MAIL4_REPO" grep -l -F "subject: 'Ship #${SHIP} workstream review" origin/main -- messages 2>/dev/null || true); do
    if git -C "$MAIL4_REPO" show "$f" 2>/dev/null | sed -n '1,8p' | grep -q '^from: exec$'; then n=$((n+1)); fi
  done
  echo "$n"
}
SENT_V4="$(v4_kickoff_sent)"
if [ "${SENT_ORIGIN:-0}" -gt 0 ] || [ "${SENT_LOCAL:-0}" -gt 0 ] || [ "${SENT_V4:-0}" -gt 0 ]; then
  [ "$MODE" = dry ] && echo "ship-kickoff: #${SHIP} kickoff already sent; nothing to do"
  ship_status || echo "ship-status #${SHIP}: could not read the cycle's state; check by hand" >&2
  exit 0
fi
# Mon–Wed with no kickoff sent: the cycle never started. Say so rather than stay silent.
if [ "$DOW" -lt 3 ]; then
  echo "ship-status #${SHIP}: NO KICKOFF was sent for this week. Send it now (--if-due works Fri–Sun) and tell xian." >&2
  exit 0
fi

NEXT_START="$FRIDAY"
NEXT_END="$(python3 -c "import datetime as d;print((d.date.fromisoformat('$FRIDAY')+d.timedelta(days=6)).isoformat())")"

SUBJECT="Ship #${SHIP} workstream review: window Fri ${WSTART} → Thu ${WEND}. Write it now, while the week is fresh. Task, owner: each of you for your own lane"

write_body() {
cat <<EOF
# Ship #${SHIP}: workstream review request

Sent automatically by \`scripts/ship-kickoff.sh\` on the first Exec fire after the window closed. Exec follows with the week's context.

**Kind:** a task. Each recipient owns their own lane's review. If you've already filed for #${SHIP}, nothing more is needed.

## Window

**Friday ${WSTART} → Thursday ${WEND}.** Work from ${FRIDAY} on belongs to the next Ship.

## When

**Write your report as soon as possible — meaning immediately, or, if that would derail genuinely focused work, at your next opportunity.** No later than Saturday midday, but treat that as the point where I nudge you, not as when it's due.

**Every hour you file earlier is an hour of PM reading time returned**, on a report whose value decays as the window recedes. **If you're blocked, say so now** rather than filing late silently — that's what the backstop is actually for.

(Wording required by \`draft-weekly-ship\` Step 0. Don't paraphrase it in this script.)

## The frame (xian's standing ask)

**Show what a user can do this week that they couldn't do last week.** If the honest answer is "nothing a user can see yet, and here is what it unblocks", write that.

## Your lane against the goals (xian, 2026-11-27)

Before the activity, a short **"Against the goals"** section: for each sprint goal your lane owns or contributes to (the current sprint file under \`docs/internal/planning/\`), say where it stands at the window's end (done, how far, or not started) and what moved it this week. One line per goal. If your lane owns none, say which goal your week served. xian asked for this so the review shows each seat's progress toward the goals, not only what it did.

## Progress claims

Every progress claim carries \`Verified how:\` with the method you ran **this time**, the layer it measured, and the denominator. If a claim rests on an earlier check, say so. Run \`date\` before writing any time.

## Next week

A short **"Next week"** section: what you intend to land ${NEXT_START} to ${NEXT_END}, and what you're blocked on. Two or three lines.

## File it

Send it to \`exec\` on mail v4 (\`scripts/mail4.py send --to exec --type reply\`), with a subject that starts \`workstream-${SHIP}-{your-role}-{date}\`. The status line counts a review by that subject, so keep the word \"workstream\" and the Ship number in it. A file sent with \`scripts/mail-send.sh\` to \`mailboxes/exec/inbox/\` as \`workstream-${SHIP}-{your-role}-{date}.md\` is still counted.

— Exec
EOF
}

if [ "$MODE" = dry ]; then
  echo "ship-kickoff (dry run for ${TODAY}): would send on v4 to: ${ROLES}"
  echo "subject: ${SUBJECT}"
  echo "----"
  write_body
  exit 0
fi

BODY="$(mktemp "${TMPDIR:-/tmp}/ship-kickoff-${SHIP}.XXXXXX")"
write_body > "$BODY"
# shellcheck disable=SC2086  # ROLES is a space-separated list on purpose; --to takes several roles.
python3 scripts/mail4.py send --as exec --to $ROLES --type task --due none --subject "$SUBJECT" --body-file "$BODY"
rm -f "$BODY"
if [ "$(v4_kickoff_sent)" -gt 0 ]; then
  echo "ship-kickoff: #${SHIP} kickoff sent on v4 and on the mail repo's origin/main"
else
  echo "ship-kickoff: #${SHIP} kickoff NOT confirmed on the mail repo's origin/main — check by hand" >&2
  exit 1
fi
