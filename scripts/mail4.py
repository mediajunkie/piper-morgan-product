#!/usr/bin/env python3
"""mail4.py — mail v4 pilot: one file per message, read-side delivery, single-writer acks.

Design: dev/2026/10/03/spec-eval/proposal-mail-v4-fan-out-on-read.md (Spec, PM-approved 2026-10-03).
Ops doc: docs/internal/operations/mail-v4-pilot.md.

Messages live in the PRIVATE repo mediajunkie/piper-morgan-mail (clone at ~/Development/piper-morgan-mail,
override with PIPER_MAIL4_REPO). Every write is a commit built with commit-tree on top of a freshly
fetched origin/main (throwaway index, retried on a non-fast-forward), so the clone's working tree is
never read or written and two seats can't collide. Every read is from origin/main's objects.

  mail4.py send --to exec [--cc cio] --type fyi|task|decision-request|ruling-relay|reply \
                --subject "..." [--due YYYY-MM-DD[' HH:MM']|none] [--in-reply-to ID] [--body-file F | < body]
  mail4.py inbox [--role R] [--show|--ids]  unacknowledged messages addressed to R
  mail4.py read ID [--body-only]            print one message (and mark it seen in this worktree);
                                            --body-only drops the header, so nobody pipes it to trim
  mail4.py send ...                         refused while mail to you is unread (the default since 2649;
                                            --require-read is kept and does nothing more), or while the
                                            mail cites a mail id you haven't read or sent (2649 item 2)
  mail4.py send ... --ignore-unread "why"   send anyway; the reason and the ids go in the footer
                                            A send acks as done the mail its --in-reply-to answers (item 11),
                                            unless --still-owed (the reply doesn't finish it).
  mail4.py send ... --git-unchecked "why"   send although a named hash/branch isn't so here (footer)
  mail4.py send ... --evidence F [F ...]    warn on body numbers found in none of the files (trial)
  mail4.py ack ID [read|done|declined] [--note "..."]   refused if `read` never printed ID here,
                                            or printed it only into a pipe (Exec 01M9R9DVX6, 12-13)
  mail4.py ack ... --unread-ok "why"        ack anyway; the reason goes in the ack line (Exec, HOST 12-12)
  mail4.py check [--canary]                 cohort-wide: denominator always printed, overdue listed
  mail4.py stats                            files and commits per message (pilot instrumentation)
  mail4.py owed [--role R] [--hours 24] [--max 10]   owed mail to a seat (to:, ack required or a task or
                                            decision request, unacked) older than --hours; exit 1 over --max
                                            (root-cause proposal item 13: the STOP step's bound)
                                            An ack clears it; ack `done` when you acted (Arch 01M9VH4TFR).

Exit codes: 0 ok / clean; 1 overdue required-ack messages found; 2 canary failed or bad input;
3 could not measure (fetch error, no messages scanned). Never a bare all-clear: `check` always
prints what it scanned.

Pilot scope (the proposal's rule): only messages whose sender AND every recipient are pilot roles in
roles.yaml go through v4; anything else is refused with a pointer to scripts/mail-send.sh (v3).
PM ('xian') is never addressable (CLAUDE.md, PM ruling 2026-10-03): PM-bound items go to exec.

Cost: one fetch + one commit per send/ack. Benefit: none yet: measuring (pilot).
Review: 2026-10-22 done (dev/2026/10/22/mail-v4-pilot-review-2026-10-22.md); next 2026-11-05. Owner: CIO.
"""

import argparse
import datetime as dt
import io
import os
import random
import re
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

PT = ZoneInfo("America/Los_Angeles")
REPO = Path(os.environ.get("PIPER_MAIL4_REPO", str(Path.home() / "Development/piper-morgan-mail")))
TYPES = ("fyi", "task", "decision-request", "ruling-relay", "reply", "canary")
ACK_DEFAULT = {"task": True, "decision-request": True, "canary": True}
ACK_STATES = ("read", "done", "declined")
FORBIDDEN = ("xian", "pm", "ceo")
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


# ADR-084 D6: a ruling that puts a step on xian's hands names, in the same text, the standing
# access that would remove it. A relay that reads as putting a step on him and has no such
# line gets a warning. It is still sent: the words below are a guess at what a step looks like,
# and Exec makes the real check.
# Tightened 2026-11-23 (the v4 review, dev/2026/11/23/mail-v4-review-2026-11-23.md): on 65 relays
# the old form fired 7 times, 3 rightly. It read any verb within 80 characters of "xian" ("xian's
# 11-13 yes for 2364's runs", "xian's own edits", "his console screenshots") and missed "that step is
# xian's". The verb must now follow "xian" (not "xian's") within three words.
XIAN_STEP = re.compile(
    r"\bxian\b(?!')(?:\s+\S+){0,3}?\s+(?:runs?|pastes?|types?|clicks?|loads?|sets?|signs? in|"
    r"creates?|edits?|installs?|rotates?|confirms?)\b"
    r"|\b(?:xian's|his) (?:hand|hands|paste|terminal|console)\b(?! screenshot)"
    r"|\b(?:step|item|run|paste|read) (?:is|stays|is still) (?:xian's|his)\b"
    r"|\bneeds xian\b"
    r"|\bone paste\b",
    re.IGNORECASE,
)
STANDING_ACCESS = re.compile(r"standing access|\bD6\b", re.IGNORECASE)


def d6_warning(kind, body):
    """The warning for a ruling-relay that seems to put a step on xian and names no standing
    access that would remove it, or None."""
    if kind != "ruling-relay" or not XIAN_STEP.search(body) or STANDING_ACCESS.search(body):
        return None
    return (
        "send: note (ADR-084 D6): this ruling-relay reads as putting a step on xian's hands and "
        "has no line naming the standing access that would remove it. If it does put a step on "
        "him, follow up with that line (or 'none exists, because ...'). Sent anyway."
    )


# The clock rule (xian's yes 2026-11-18, relayed by Comms; CIO's 11-13 proposal): an estimated minute
# (`17:4x`) in a body or an ack note is refused. A time quoted from someone else goes in backticks.
# Times ahead of the clock are not checked here: a body can name a time still to come.
ESTIMATED_MINUTE = re.compile(r"\b\d{1,2}:\d[xX]\b")


def estimated_minutes(text):
    """The `HH:Mx` forms in ``text`` outside code fences and backticks."""
    bare = re.sub(r"```.*?```", "", text or "", flags=re.S)
    bare = re.sub(r"`[^`\n]*`", "", bare)
    return [m.group(0) for m in ESTIMATED_MINUTE.finditer(bare)]


def clock_refusal(where, text):
    """The refusal message for ``text`` with an estimated minute outside backticks, or None."""
    found = estimated_minutes(text)
    if not found:
        return None
    return (
        f"{where}: refused (clock rule, xian 2026-11-18): {', '.join(found)} is an estimated minute. "
        "Read `date` and write the minute, or put a time you are quoting in backticks."
    )


class Unmeasured(Exception):
    pass


# The git-state check (xian's go 2026-12-07 via Exec 01M997KV2D; CIO's count 2eeaf95fec found 9 of 65
# same-day corrections in one week were a mail naming git state that wasn't so). Send refuses a body or
# subject that names a commit hash no local repo has, a branch said to be on origin that origin lacks,
# or a placeholder where a hash should be. `--git-unchecked REASON` sends anyway, with the reason and
# what failed in the footer. The checker fails open: if it can't look (no repo, no network), it says so
# and sends, so a broken check never stops mail.
HASH = re.compile(r"(?<![\w.\-])[0-9a-f]{7,40}(?![\w\-])")
ORIGIN_BRANCH = re.compile(
    r"\borigin/([A-Za-z0-9_][A-Za-z0-9_./\-]*?)(?=\.\.|\.?(?:[^A-Za-z0-9_./\-*{]|$))"
)
_BRANCH = r"(?<![\w/])((?:claude|feat|fix|chore|docs|lead|arch|web|hotfix|release)/[A-Za-z0-9_./\-]*[A-Za-z0-9_])(?![\w/*{])"
# "`lead/x` is on origin", "Branch `lead/x` on origin", "on origin for your reads: `lead/x`"
ON_ORIGIN = re.compile(_BRANCH + r"[^.\n]{0,60}?\b(?:on|pushed to)\s+origin\b")
ORIGIN_THEN = re.compile(r"\b(?:on|pushed to)\s+origin\b[^.\n]{0,60}?" + _BRANCH)
# A name ending in a file extension is a path (`docs/x/y.md`), not a branch.
FILE_EXT = re.compile(r"\.(?:md|py|sh|ya?ml|json|txt|toml|csv|tsv|html|log|js|ts)$")
# A sentence about a branch going away names it without claiming it is there.
GONE = re.compile(r"delet|remov|prun|\bgone\b|no longer|\bnot\b|n't\b", re.I)
PLACEHOLDER = re.compile(
    r"\b(?:commit|hash|sha)\s+(?:TBD|TODO|XXX+|xxx+|\?{2,}|<[^>\s]{1,20}>)"
    r"|(?<![\w\-])(?:[0-9a-f]*x{4,}[0-9a-f]*|0{7,40}|abc1234|1234567|deadbeef)(?![\w\-])",
)
# A hash cut short where the whole one belongs (`7f…`, 12-04). Checked inside backticks too.
# Two or three characters must hold a letter as well as a digit, so a number such as `01…` (a
# regex example in Arch's 12-13 mail, 2671) isn't taken for a hash; four to six need a digit.
CUT_HASH = re.compile(
    r"`(?:(?=[0-9a-f]{0,2}[a-f])(?=[0-9a-f]{0,2}\d)[0-9a-f]{2,3}|(?=[0-9a-f]*\d)[0-9a-f]{4,6})"
    r"(?:…|\.{3})`"
)
# Lengths checked: this repo quotes 10-character hashes, and 11, 12 and 40 are the other forms in use.
# 7 and 8 are skipped (other repos and content hashes use them), and 14 is a Fly machine id.
HASH_LENGTHS = (10, 11, 12, 40)
HOME = Path.home()
PRODUCT = Path(__file__).resolve().parent.parent


def hash_repos():
    env = os.environ.get("PIPER_MAIL4_HASH_REPOS")
    if env is not None:
        return [Path(x) for x in env.split(os.pathsep) if x]
    names = (
        "mediajunkie",
        "piper-morgan-website",
        "designinproduct",
        "dispatch",
        "piper-morgan-plugin",
    )
    return [PRODUCT, REPO, *[HOME / "Development" / n for n in names]]


def _strip_quoted(text):
    """Text with code fences and quoted lines removed: a hash someone else wrote is theirs to check."""
    bare = re.sub(r"```.*?```", "", text or "", flags=re.S)
    return "\n".join(l for l in bare.splitlines() if not l.lstrip().startswith(">"))


def hash_tokens(text):
    out = []
    for m in HASH.finditer(_strip_quoted(text)):
        t = m.group(0)
        if (
            len(t) in HASH_LENGTHS
            and re.search(r"[a-f]", t)
            and re.search(r"\d", t)
            and t not in out
        ):
            out.append(t)
    return out


def branch_tokens(text):
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", _strip_quoted(text)):
        if GONE.search(re.sub(r"`[^`\n]*`|\S*/\S*", " ", sentence)):  # not inside a name
            continue
        found = [m.group(1) for m in ORIGIN_BRANCH.finditer(sentence)]
        found += [m.group(1) for m in ON_ORIGIN.finditer(sentence)]
        found += [m.group(1) for m in ORIGIN_THEN.finditer(sentence)]
        for b in found:
            b = b.rstrip(".")
            # A file path, not a branch (CIO 12-23: a docs/ path held a send).
            if FILE_EXT.search(b):
                continue
            if b and b != "HEAD" and not b.endswith("/") and b not in out:
                out.append(b)
    return out


def placeholder_tokens(text):
    quoted = _strip_quoted(text)
    bare = re.sub(r"`[^`\n]*`", "", quoted)
    found = [m.group(0) for m in PLACEHOLDER.finditer(bare)]
    found += [m.group(0) for m in CUT_HASH.finditer(quoted)]
    return list(dict.fromkeys(found))  # each once, in order


def _has_commit(repo, h):
    """True if ``repo`` has ``h`` as a commit. A prefix that is ambiguous between objects, one of
    them a commit, counts as found: the mail's claim isn't shown false (Arch 01M998FEX2)."""
    r = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "-e", f"{h}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    if r.returncode == 0:
        return True
    return (
        "is ambiguous" in r.stderr
        and re.search(r"^hint:\s+\S+ commit\b", r.stderr, re.M) is not None
    )


def missing_hashes(hashes, repos=None):
    """The hashes no repo in ``repos`` has as a commit (after one fetch of the product repo)."""
    repos = [r for r in (repos if repos is not None else hash_repos()) if (r / ".git").exists()]
    left = [h for h in hashes if not any(_has_commit(r, h) for r in repos)]
    if left and (PRODUCT / ".git").exists():
        subprocess.run(["git", "-C", str(PRODUCT), "fetch", "-q", "origin"], capture_output=True)
        left = [h for h in left if not _has_commit(PRODUCT, h)]
    return left


def origin_heads():
    """Branch names on the product repo's origin, or None if it couldn't be read."""
    r = subprocess.run(
        ["git", "-C", str(PRODUCT), "ls-remote", "--heads", "origin"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if r.returncode != 0:
        return None
    return {
        line.split("refs/heads/", 1)[1] for line in r.stdout.splitlines() if "refs/heads/" in line
    }


def git_state_problems(text, heads_fn=origin_heads, missing_fn=missing_hashes):
    """(problems, notes): what the git-state check refuses, and what it couldn't check."""
    problems, notes = [], []
    for p in placeholder_tokens(text):
        problems.append(f"placeholder where a hash should be: {p}")
    hashes = hash_tokens(text)
    if hashes:
        for h in missing_fn(hashes):
            problems.append(f"no repo here has commit {h}")
    branches = branch_tokens(text)
    if branches:
        heads = heads_fn()
        if heads is None:
            notes.append("couldn't read origin's branches; branch names not checked")
        else:
            for b in branches:
                if b not in heads:
                    problems.append(f"origin has no branch {b}")
    return problems, notes


# The numbers trial (same go): `--evidence FILE ...` warns about each number in the body that appears
# in none of the files. A warning, never a refusal; the message records how many numbers it checked
# and which didn't match, so the next weekly count can see whether the trial helped.
NUMBER = re.compile(r"(?<![\w.:/\-])\d+(?:[.,]\d+)?%?(?![\w:/\-]|\.\d)")
NOT_A_CLAIM = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}-\d{2}\b|\b\d{1,2}:\d{2}\b|\b\d{4}/\d{2}/\d{2}\b"
)


# An issue number is a name, not a count (week one of the trial: 33 of 111 unmatched; CIO 12-14,
# dev/2026/12/14/numbers-trial-week-one-2026-12-14.md). "issue 2660", "issues 2577 and 2578",
# "#2660", "PR 12" are skipped.
ISSUE_REF = re.compile(
    r"(?i)\b(?:issues?|prs?|pull requests?)\s+\d+(?:\s*(?:,|and|&|or)\s*\d+)*|#\d+"
)


# Week two (CIO 12-21, dev/2026/12/21/claims-ahead-of-check-count-2026-12-21.md; Arch 01MACXJYFF):
# a model version next to a model name ("Sonnet 4.6", 22 of 375 unmatched) names a model, and an
# integer of 10 or more digits is a comment, run or check id (9 of 375), not a count.
MODEL_REF = re.compile(
    r"(?i)\b(?:opus|sonnet|haiku|fable|claude|gpt|gemini|llama|qwen|mistral)[\s-]*\d+(?:\.\d+)*"
)
LONG_ID_DIGITS = 10


def _number_tokens(text):
    """(value, written with %, written with $) for each claim-like number in the body, each value
    once."""
    bare = MODEL_REF.sub(" ", ISSUE_REF.sub(" ", NOT_A_CLAIM.sub(" ", _strip_quoted(text))))
    out, seen = [], set()
    for m in NUMBER.finditer(bare):
        raw = m.group(0)
        n = raw.rstrip("%").replace(",", "")
        if len(n.replace(".", "")) < 2 or n in seen:
            continue
        if "." not in n and len(n) >= LONG_ID_DIGITS:
            continue
        seen.add(n)
        out.append((n, raw.endswith("%"), m.start() > 0 and bare[m.start() - 1] == "$"))
    return out


def body_numbers(text):
    return [n for n, _, _ in _number_tokens(text)]


def unmatched_numbers(text, evidence, priced=None):
    """Body numbers whose value appears nowhere in ``evidence``. Compared by value, so 65 matches
    the meter's 65.0% (12-07: the first real use flagged 11 of 11 on that alone)."""
    ev = re.sub(  # a date or clock time in the evidence vouches for no count
        r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?|\b\d{1,2}:\d{2}\b", " ", evidence
    )
    have = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", ev.replace(",", ""))}
    toks = _number_tokens(text)
    nums = [n for n, _, _ in toks]
    miss = [(n, pct, usd) for n, pct, usd in toks if float(n) not in have]
    # A ratio derived from two counts the body states, both in the evidence, is computed, not typed
    # (week one: 22 of 111 unmatched). Only the body's own matched numbers are used, so a large
    # evidence file can't vouch for any decimal by accident. Compared at the decimals written,
    # as a fraction or a percentage.
    vouched = [float(n) for n in nums if float(n) in have and float(n) != 0]
    out = []
    for n, pct, usd in miss:
        if _derived(n, pct, vouched):
            continue
        how = usd and _priced(n, vouched, have)
        if how:
            # Arch 01MACYAD7T: the factor may be any evidence number, so every priced acceptance is
            # recorded for the week's hand read; a wrong one counts against the refusal bar.
            if priced is not None:
                priced.append(how)
            continue
        out.append(n)
    return out


def _priced(n, vouched, have):
    """A dollar figure is computed when it is a price times a call count, both in the evidence (Arch
    01MACXJYFF). The count must also be one of the body's own vouched integers, as with a ratio, so a
    large price table can't vouch for any figure by accident. Compared at the decimals written.
    Returns "figure=factorxcount" for the first pair that matches (recorded by the caller), else ""."""
    places = len(n.split(".")[1]) if "." in n else 0
    want = float(n)
    counts = [c for c in vouched if c == int(c) and c > 1]
    for c in counts:
        for p in sorted(have):
            if p > 0 and round(p * c, places) == want:
                return f"{n}={p:g}x{c:g}"
    return ""


def _derived(n, pct, vouched):
    """Only a decimal may be a fraction a/b, and only a number written with % may be 100*a/b. A
    bare integer is a count, and counts are what the trial checks: never derived (Arch 01M9VMJC8E)."""
    fraction = "." in n and not pct
    if not (fraction or pct):
        return False
    places = len(n.split(".")[1]) if "." in n else 0
    want = float(n)
    for a in vouched:
        for b in vouched:
            if a == b:
                continue
            q = 100 * a / b if pct else a / b
            if round(q, places) == want:
                return True
    return False


def git(*args, input=None, check=True):
    r = subprocess.run(
        ["git", "-C", str(REPO), *args],
        input=input,
        capture_output=True,
        text=isinstance(input, str) or input is None,
    )
    if check and r.returncode != 0:
        err = r.stderr if isinstance(r.stderr, str) else r.stderr.decode()
        raise RuntimeError(f"git {' '.join(args[:3])}: {err.strip()}")
    return r


def fetch_tip():
    if not (REPO / ".git").exists():
        raise Unmeasured(
            f"no clone at {REPO}: git clone git@github.com:mediajunkie/piper-morgan-mail.git {REPO}"
        )
    try:
        git("fetch", "-q", "origin", "main")
        return git("rev-parse", "origin/main").stdout.strip()
    except RuntimeError as e:
        raise Unmeasured(str(e))


def show(tip, path):
    r = git("show", f"{tip}:{path}", check=False)
    return r.stdout if r.returncode == 0 else None


def ls(tip, prefix):
    r = git("ls-tree", "-r", "--name-only", tip, "--", prefix, check=False)
    return [p for p in r.stdout.splitlines() if p]


def ulid():
    ms = int(time.time() * 1000)
    t = "".join(CROCKFORD[(ms >> (5 * i)) & 31] for i in reversed(range(10)))
    return t + "".join(random.choice(CROCKFORD) for _ in range(16))


def now_pt():
    return dt.datetime.now(PT)


def my_role():
    r = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True)
    b = r.stdout.strip()
    if b.startswith("claude/") and b.endswith("-cycle"):
        return b[len("claude/") : -len("-cycle")]
    return None


def load_roles(tip):
    txt = show(tip, "roles.yaml")
    if txt is None:
        raise Unmeasured("roles.yaml missing on origin/main of the mail repo")
    roles = (yaml.safe_load(txt) or {}).get("roles", {})
    check_send_only(roles)
    return roles


# Row 11l (HOST's ruling 01MAQ6MZMX, 12-25): a send_only role (the duty-cycle watchdog) sends, never
# receives, and only to the roles in its sends_to. It has no inbox, canary or owed list. Every other
# role behaves as before: the skips below are one filter on the role set (Arch, same thread).
def send_only_roles(roles):
    return {r for r, v in roles.items() if (v or {}).get("send_only")}


def check_send_only(roles):
    """HOST condition 2: a bad sends_to fails loudly when roles.yaml loads, so a typo can't send an
    alert nowhere."""
    so = send_only_roles(roles)
    problems = []
    for r, v in roles.items():
        v = v or {}
        targets = v.get("sends_to")
        if r in so:
            if not v.get("pilot"):
                problems.append(f"{r}: send_only needs pilot: true")
            if not isinstance(targets, list) or not targets:
                problems.append(f"{r}: send_only needs a non-empty sends_to list")
                continue
            for t in targets:
                if t not in roles or not (roles.get(t) or {}).get("pilot"):
                    problems.append(f"{r}: sends_to names {t!r}, not a pilot role")
                elif t in so:
                    problems.append(f"{r}: sends_to names {t!r}, a send_only role")
        elif targets is not None:
            problems.append(f"{r}: sends_to is only for a send_only role")
    if problems:
        raise RuntimeError("roles.yaml: " + "; ".join(problems))


def refuse_send_only(role, roles, what):
    """inbox, owed and the canary have nothing to do for a send_only role; say so, exit 2."""
    if role in send_only_roles(roles):
        print(f"{what}: {role} is send_only (no inbox); nothing to {what}", file=sys.stderr)
        return 2
    return None


def commit(changes, message, attempts=6):
    """changes: {path: fn(old_text_or_None) -> new_text}. Rebuilt on the fresh tip every attempt."""
    for n in range(attempts):
        tip = fetch_tip()
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(td) / "index"))

            def g(*a, input=None):
                r = subprocess.run(
                    ["git", "-C", str(REPO), *a],
                    input=input,
                    capture_output=True,
                    text=True,
                    env=env,
                )
                if r.returncode != 0:
                    raise RuntimeError(f"git {a[0]}: {r.stderr.strip()}")
                return r.stdout.strip()

            g("read-tree", tip)
            for path, fn in changes.items():
                blob = g("hash-object", "-w", "--stdin", input=fn(show(tip, path)))
                g("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
            tree = g("write-tree")
            c = g("commit-tree", tree, "-p", tip, "-m", message)
        r = git("push", "-q", "origin", f"{c}:refs/heads/main", check=False)
        if r.returncode == 0:
            return c
        time.sleep(1 + n)
    raise RuntimeError(f"push failed after {attempts} attempts")


def parse(text):
    if not text.startswith("---\n"):
        return {}, text
    head, _, body = text[4:].partition("\n---\n")
    return yaml.safe_load(head) or {}, body


def show_many(tip, paths):
    """Each path's text at tip, from one `git cat-file --batch` process ({path: text or None}).

    Until 2026-11-23 all_messages ran one `git show` per message. At 2,145 messages that took 55 s
    per `inbox` call, and Pard's mail-wake, which calls it once per seat, took about 17 minutes a
    pass (Pard's memo, 11-23)."""
    if not paths:
        return {}
    r = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "--batch"],
        input="".join(f"{tip}:{p}\n" for p in paths).encode(),
        capture_output=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"git cat-file --batch: {r.stderr.decode().strip()}")
    out, data, pos = {}, r.stdout, 0
    for p in paths:
        nl = data.index(b"\n", pos)
        header = data[pos:nl].split()
        pos = nl + 1
        if len(header) < 3 or header[1] == b"missing":
            out[p] = None
            continue
        size = int(header[2])
        out[p] = data[pos : pos + size].decode("utf-8", errors="replace")
        pos += size + 1  # the content is followed by one newline
    return out


def all_messages(tip):
    out = []
    paths = [p for p in ls(tip, "messages") if p.endswith(".md")]
    texts = show_many(tip, paths)
    for p in paths:
        meta, body = parse(texts.get(p) or "")
        if meta.get("id"):
            meta["_path"] = p
            meta["_body"] = body
            out.append(meta)
    return out


def acks(tip, role):
    d = {}
    for line in (show(tip, f"acks/{role}.log") or "").splitlines():
        parts = line.split(" ", 3)
        if len(parts) >= 3:
            d.setdefault(parts[0], []).append(parts[2])
    return d


def last_ack(tip, role):
    # A seat can read and ack per message (`read ID`, `ack ID`) without ever running `inbox`, so a
    # missing canary alone doesn't mean unread mail (Exec, 10-28). Report the last non-canary ack too.
    days = []
    for line in (show(tip, f"acks/{role}.log") or "").splitlines():
        parts = line.split(" ", 3)
        if len(parts) >= 3 and not (len(parts) == 4 and parts[3].startswith("canary")):
            days.append(parts[1][:10])
    return max(days, default=None)


def recipients(m):
    return list(m.get("to") or []) + list(m.get("cc") or [])


def age_days(m):
    try:
        t = dt.datetime.fromisoformat(str(m["sent_at"]))
        return (now_pt() - t).total_seconds() / 86400
    except Exception:
        return 0.0


def parse_due(due):
    """A due is a date (overdue the day after) or a Pacific date and time (overdue after that minute)."""
    due = str(due).strip()
    if len(due) == 10:
        return dt.date.fromisoformat(due)
    return dt.datetime.fromisoformat(due.replace(" ", "T")).replace(tzinfo=PT)


def overdue(m):
    if not m.get("requires_ack"):
        return False
    due = m.get("due")
    if due:
        d = parse_due(due)
        if isinstance(d, dt.datetime):
            return now_pt() > d
        return now_pt().date() > d
    return age_days(m) > 1.0


# A subject that sets a deadline ("one reply by 23:00", "before Friday", "due 10-30"). Exec's 10-22 audit:
# two freeze asks said "by 23:00" only in the subject, with due null, so no check could see them go late.
DEADLINE = re.compile(
    r"\b(by|before|until|due|deadline|no later than)\b[^,;:]{0,12}?"
    r"(\d{1,2}:\d{2}|\d{4}-\d{2}-\d{2}|\d{1,2}-\d{2}\b|today|tonight|tomorrow|eod|noon|"
    r"mon|tue|wed|thu|fri|sat|sun)",
    re.I,
)


# --- Read-before-send (CIO 2026-12-05; Arch 01M93WD4C9 suggested it, HOST 01M93WG7GD shaped it) ---
# Five of Arch's rulings in one day went out while replies on the same thread sat unread, and two
# needed corrections. `send --require-read` (or PIPER_MAIL4_REQUIRE_READ=1) refuses while mail to the
# sender is UNREAD, not unacknowledged: HOST's caution was that an unacked rule is passed fastest by
# acking without reading, the very slip. So `read ID` (and `inbox --show`) writes the id to a local
# seen list in this worktree's git dir; an ack does not count. The list starts the first time it is
# made, so older mail doesn't count. `--ignore-unread "reason"` sends anyway and writes the reason and
# the unread ids into the sent mail's footer, so overrides can be counted.


def seen_path():
    override = os.environ.get("PIPER_MAIL4_SEEN")
    if override:
        return Path(override)
    r = subprocess.run(["git", "rev-parse", "--git-dir"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip()).resolve() / "mail4-seen.log"


def seen_load(whole_only=False):
    """(start, ids): start is when the list began (None if there is none yet).

    A line marked `piped` is a print that went into a pipe (see stdout_piped). `send --require-read`
    counts it; `ack` passes whole_only=True and counts only prints that were not piped."""
    path = seen_path()
    if path is None or not path.exists():
        return None, set()
    start, ids = None, set()
    for line in path.read_text().splitlines():
        if line.startswith("# start "):
            start = start or line[len("# start ") :].strip()
        elif line.strip():
            parts = line.split()
            if whole_only and PIPED in parts[2:]:
                continue
            ids.add(parts[0])
    return start, ids


# --- Piped reads (CIO 2026-12-13; Exec 01M9R9DVX6 asked) ---
# Exec ran `mail4.py read ID | tail -n +17 | head -8`, then acked: `read` had printed the whole
# message, but the reader saw 8 lines of it. The tool can't see what a pipe keeps, but it can see that
# its stdout is a pipe (or /dev/null). Under the Claude Code Bash tool a plain command's stdout is a regular file and
# a piped one is a FIFO (measured on Amber, 2.1.346, 12-13), and a terminal is a tty. So a print into a
# FIFO is recorded as `piped`, and an ack needs at least one print that wasn't. `read --body-only`
# drops the header, so the usual reason to pipe it is gone. A redirect to a file still counts as read.
PIPED = "piped"


def stdout_piped():
    """The stdout type when the print went somewhere other than a terminal or a regular file
    ("fifo" for a pipe, "char-device" for /dev/null, "socket", "other"), else "". `> /dev/null`
    shows nothing and isn't a pipe. No real fd (a test's StringIO) is "". HOST 01M9RA4K66 asked
    that the type be recorded and named in the refusal, so a harness whose plain stdout is a pipe
    is told apart from an unread message."""
    try:
        fd = sys.stdout.fileno()
        if os.isatty(fd):
            return ""
        mode = os.fstat(fd).st_mode
    except (OSError, ValueError, AttributeError, io.UnsupportedOperation):
        return ""
    if stat.S_ISREG(mode):
        return ""
    if stat.S_ISFIFO(mode):
        return "fifo"
    if stat.S_ISCHR(mode):
        return "char-device"
    if stat.S_ISSOCK(mode):
        return "socket"
    return "other"


def seen_pipe_kinds():
    """{id: stdout type of its last piped print}, from the seen list ("" when not recorded)."""
    path = seen_path()
    out = {}
    if path is None or not path.exists():
        return out
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) >= 3 and not line.startswith("#") and parts[2] == PIPED:
            out[parts[0]] = parts[3] if len(parts) > 3 else ""
    return out


def seen_mark(ids, piped=False):
    """Best effort: a failure here can only make --require-read refuse, never pass."""
    path = seen_path()
    if path is None or not ids:
        return None
    try:
        new = not path.exists()
        with open(path, "a", encoding="utf-8") as f:
            stamp = now_pt().isoformat(timespec="seconds")
            if new:
                f.write(f"# start {stamp}\n")
            for i in ids:
                mark = ""
                if piped:
                    mark = f" {PIPED}" + (f" {piped}" if isinstance(piped, str) else "")
                f.write(f"{i} {stamp}{mark}\n")
        return path
    except OSError:
        return None


def seen_start_now():
    path = seen_path()
    if path is None:
        return None
    stamp = now_pt().isoformat(timespec="seconds")
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"# start {stamp}\n")
    except OSError:
        return None
    return stamp


def unread_for(msgs, role, start, seen):
    """Mail to `role` from someone else, sent since the seen list began, never printed by `read`."""
    t0 = dt.datetime.fromisoformat(start)
    return sorted(
        (
            m
            for m in msgs
            if role in recipients(m)
            and m.get("from") != role
            and m.get("type") != "canary"
            and dt.datetime.fromisoformat(str(m["sent_at"])) >= t0
            and m["id"] not in seen
        ),
        key=lambda m: str(m["sent_at"]),
    )


# --- Acks from before read-before-ack count as reads for send (CIO 12-14) ---
# Until `33ce8c5e49` (12-12 15:48 PT) an ack needed no read, so the seen list was the only proof of
# a read and older acks were left out. From then on an ack needs a whole print in that worktree, so
# every later ack is already in the seen list. What that left behind was a fixed pile: mail acked
# before 12-12 and never printed by `read` here (CXO 76, PPM 48), which the send check named as
# unread on every send. Measured 12-14 over the 29 overrides since batch 1 landed: 21 named only
# such mail. Each seat then overrode every send, and a truly unread mail would hide in that list.
# So an ack written before the cutoff counts as a read for this check; nothing after it does.
# Arch 01M9TXJVT4: ack lines are plain text any seat can commit, so the logs are read at a pinned
# mail-repo commit (the last one touching acks/ at or before the cutoff), not at the tip; a
# back-dated line written later can't enter. The timestamp compare stays as a second belt, and a
# line whose time doesn't compare is skipped. If the pin isn't in this clone's history, nothing counts.
ACK_READ_SINCE = "2026-12-12T15:48:56-08:00"
# ACK_READ_SINCE is the commit time of 33ce8c5e49 (`git log -1 --format=%cI 33ce8c5e49`, this repo).
# ACKS_PIN, from the mail repo: `git log -1 --format='%H %cI' --until=<ACK_READ_SINCE> origin/main -- acks/`
# printed 5d6bdf7148a3a64eb89fb5e80d11036f322140a9 2026-12-12T15:48:17-08:00 (CIO, 12-14). Both are
# constants on purpose (HOST 01M9TXQ02V): a lookup at send time would move with a rewritten history.
ACKS_PIN = "5d6bdf7148a3a64eb89fb5e80d11036f322140a9"


def acked_before_read_rule(tip, role):
    """Ids `role` acked before ACK_READ_SINCE, read from acks/<role>.log at ACKS_PIN."""
    if git("merge-base", "--is-ancestor", ACKS_PIN, tip, check=False).returncode != 0:
        return set()
    cut = dt.datetime.fromisoformat(ACK_READ_SINCE)
    out = set()
    for line in (show(ACKS_PIN, f"acks/{role}.log") or "").splitlines():
        parts = line.split(" ", 3)
        if len(parts) < 3:
            continue
        try:
            if dt.datetime.fromisoformat(parts[1]) < cut:
                out.add(parts[0])
        except (ValueError, TypeError):
            continue
    return out


# --- Mail ids cited in a send (2649 items 2 and 11) ---
# The cohort cites a mail by its full 26-character id or by its first 10 (the millisecond stamp).
# A token shorter than 10 isn't counted; an id that matches no message isn't a mail id we know and
# is left alone.
MAIL_ID = re.compile(r"(?<![0-9A-Za-z])01[0-9A-HJKMNP-TV-Z]{8,24}(?![0-9A-Za-z])")
# Two class characters at least after "01", so "2026-12-01..." or "rows 01…" in ordinary text
# is never read as an elided id (Arch 01M9RC78S1).
CUT_ID = re.compile(r"(?<![0-9A-Za-z])01[0-9A-HJKMNP-TV-Z]{2,23}(?:…|\.{3})")


def cited_mail(text, msgs):
    """(messages cited, ambiguous prefixes), each message once, in order of first mention."""
    out, ids, ambiguous = [], set(), []
    for tok in MAIL_ID.findall(text):
        hits = [m for m in msgs if str(m.get("id", "")).startswith(tok)]
        if len(hits) > 1:
            if tok not in ambiguous:
                ambiguous.append(tok)
        elif hits and hits[0]["id"] not in ids:
            ids.add(hits[0]["id"])
            out.append(hits[0])
    return out, ambiguous


def before_start(m, start):
    try:
        return bool(start) and dt.datetime.fromisoformat(
            str(m["sent_at"])
        ) < dt.datetime.fromisoformat(start)
    except (KeyError, ValueError):
        return False


def cite_ok(m, sender, start, seen):
    return (
        m.get("from") == sender
        or m["id"] in seen
        or m.get("type") == "canary"
        or before_start(m, start)
    )


def cmd_send(a):
    sender = a.as_role or my_role()
    if not sender:
        print("send: can't infer your role from the branch; pass --as ROLE", file=sys.stderr)
        return 2
    tip = fetch_tip()
    roles = load_roles(tip)
    to, cc = a.to, a.cc or []
    everyone = [sender, *to, *cc]
    bad = [r for r in everyone if r in FORBIDDEN]
    if bad:
        print("send: PM is never addressable (CLAUDE.md 2026-10-03); address exec", file=sys.stderr)
        return 2
    unknown = [r for r in everyone if r not in roles]
    if unknown:
        print(f"send: unknown role(s) {unknown}; see roles.yaml in the mail repo", file=sys.stderr)
        return 2
    outside = [r for r in everyone if not (roles.get(r) or {}).get("pilot")]
    if outside:
        print(
            f"send: {outside} not in the v4 pilot. Use scripts/mail-send.sh (v3) for this message.",
            file=sys.stderr,
        )
        return 2
    if a.type == "canary" and (to != [sender] or cc):
        print("send: a canary goes only to yourself", file=sys.stderr)
        return 2
    # Row 11l, HOST condition 1: refused before any write.
    so = send_only_roles(roles)
    to_so = [r for r in [*to, *cc] if r in so]
    if to_so:
        print(
            f"send: {to_so} is send_only: it sends alerts and has no inbox, so it can't be addressed",
            file=sys.stderr,
        )
        return 2
    if sender in so:
        allowed = (roles.get(sender) or {}).get("sends_to") or []
        outside_so = [r for r in [*to, *cc] if r not in allowed]
        if outside_so:
            print(
                f"send: {sender} sends only to {allowed}; refused for {outside_so}",
                file=sys.stderr,
            )
            return 2
        if a.in_reply_to:
            print(f"send: {sender} has no reply path; --in-reply-to refused", file=sys.stderr)
            return 2
    due = a.due
    if due and due.lower() == "none":
        due = None
    elif due:
        try:
            parse_due(due)
        except ValueError:
            print(
                "send: --due takes YYYY-MM-DD or 'YYYY-MM-DD HH:MM' (Pacific), or none",
                file=sys.stderr,
            )
            return 2
    elif DEADLINE.search(a.subject):
        print(
            f"send: the subject sets a deadline ('{DEADLINE.search(a.subject).group(0)}') but there is no --due, "
            "so no check can see it go late. Pass --due 'YYYY-MM-DD HH:MM', or --due none if it isn't one.",
            file=sys.stderr,
        )
        return 2
    body = Path(a.body_file).read_text() if a.body_file else sys.stdin.read()
    written = body  # what the sender wrote, before any footer; item 2 reads only this
    if not body.strip():
        print("send: empty body", file=sys.stderr)
        return 2
    refusal = clock_refusal("send", body)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    warning = d6_warning(a.type, body)
    if warning:
        print(warning, file=sys.stderr)
    if a.git_unchecked is not None and not a.git_unchecked.strip():
        print("send: --git-unchecked needs a reason, which goes in the footer", file=sys.stderr)
        return 2
    try:
        problems, notes = git_state_problems(a.subject + "\n" + body)
    except Exception as e:  # fail open: a broken check never stops mail
        problems, notes = [], [f"git-state check failed ({type(e).__name__}: {e}); not checked"]
    for n in notes:
        print(f"send: note: {n}", file=sys.stderr)
    if problems and a.git_unchecked is None:
        print(
            "send: NOT SENT (git-state check, xian 2026-12-07): the mail names git state that isn't so here:",
            file=sys.stderr,
        )
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        print(
            "Fix the text, or send with --git-unchecked REASON (e.g. the hash is in a repo not on this "
            "machine); the reason goes in the footer.",
            file=sys.stderr,
        )
        return 2
    if problems:
        body = (
            body.rstrip("\n")
            + "\n\n---\nGit state not confirmed here ("
            + "; ".join(problems)
            + f"); reason: {a.git_unchecked.strip()}\n"
        )
    evidence_meta = None
    if a.evidence:
        try:
            ev = "\n".join(Path(f).read_text() for f in a.evidence)
        except OSError as e:
            print(f"send: --evidence: {e}", file=sys.stderr)
            return 2
        nums = body_numbers(body)
        priced = []
        miss = unmatched_numbers(body, ev, priced)
        evidence_meta = {"numbers": len(nums), "unmatched": miss}
        if priced:
            evidence_meta["priced"] = priced
        if miss:
            print(
                f"send: note (numbers trial): {len(miss)} of {len(nums)} number(s) appear in none of the "
                f"evidence files: {', '.join(miss)}. Sent anyway; check each was read, not typed.",
                file=sys.stderr,
            )
    if a.ignore_unread is not None and not a.ignore_unread.strip():
        print("send: --ignore-unread needs a reason, which goes in the footer", file=sys.stderr)
        return 2
    # 2649 item 1 (xian 12-12, goal 6): read-before-send is the default for every send. The flag and
    # PIPER_MAIL4_REQUIRE_READ stay accepted so old command lines still work; they add nothing now.
    if sender in so:
        # HOST condition 4 / Exec's 3: no inbox, so no read-before-send hold; and an alert cites
        # no seat's mail at all.
        return send_only_finish(a, sender, to, cc, due, body, written, tip)
    start, seen = seen_load()
    if start is None:
        start = seen_start_now()
        if start is None:
            print(
                "send: NOT SENT: --require-read can't keep its seen list here (no git dir)",
                file=sys.stderr,
            )
            return 2
        print(
            f"send: read-before-send list started {start}; mail before then doesn't count",
            file=sys.stderr,
        )
    msgs = all_messages(tip)
    unread = unread_for(msgs, sender, start, seen)
    if unread:
        old_acks = acked_before_read_rule(tip, sender)
        unread = [m for m in unread if m["id"] not in old_acks]
    if unread and a.ignore_unread is None:
        print(
            f"send: NOT SENT: {len(unread)} unread message(s) to {sender}. Read each with "
            "`mail4.py read ID` (an ack doesn't count), then send again:",
            file=sys.stderr,
        )
        # Arch 12-10: an acked-but-never-read id looked like a bug next to an inbox reading 0.
        # Say which it is, so the fix (read it) is obvious and the check isn't overridden.
        try:
            done = acks(tip, sender)
        except Exception:
            done = set()
        for m in unread:
            why = "acked, never printed by read here" if m["id"] in done else "unacked"
            print(
                f"  {m['id']}  {m.get('from', '?'):>5}  ({why})  {m.get('subject', '')}",
                file=sys.stderr,
            )
        # Last line again, so output read from the bottom (`| tail -1`) can't mistake the held list
        # for an inbox listing. CIO missed three refusals on 12-11 that way.
        print(f"send: NOT SENT, held by {len(unread)} unread (listed above)", file=sys.stderr)
        return 2
    if unread:
        body = (
            body.rstrip("\n")
            + "\n\n---\nSent with unread mail ("
            + ", ".join(m["id"] for m in unread)
            + f"); reason: {a.ignore_unread.strip()}\n"
        )
    # 2649 item 2: cite only what you've read. Every mail id in the subject, the body or
    # --in-reply-to must be one this worktree printed with `read`, one the sender sent, or one from
    # before the seen list began. An elided id (`01M9...`) is never right and is refused outright.
    cut = CUT_ID.findall(a.subject + "\n" + written)
    if cut:
        print(
            f"send: NOT SENT: elided mail id(s) {', '.join(sorted(set(cut)))}. Cite a mail id in "
            "full or by its first 10 characters, never cut with an ellipsis.",
            file=sys.stderr,
        )
        return 2
    # The text the sender wrote, not item 1's footer: that lists unread ids, and read as citations
    # they doubled every footer (Exec 01M9REJN46, from Web's 01M9REB73Y).
    cited, ambiguous = cited_mail(a.subject + "\n" + written + "\n" + (a.in_reply_to or ""), msgs)
    if ambiguous:
        print(
            f"send: NOT SENT: mail id prefix(es) {', '.join(ambiguous)} match more than one message; "
            "cite more of the id.",
            file=sys.stderr,
        )
        return 2
    not_read = [m for m in cited if not cite_ok(m, sender, start, seen)]
    if not_read and a.ignore_unread is None:
        print(
            f"send: NOT SENT: the mail cites {len(not_read)} message(s) this worktree never printed "
            "with `mail4.py read`. Read each, then send again:",
            file=sys.stderr,
        )
        for m in not_read:
            print(f"  {m['id']}  {m.get('from', '?'):>5}  {m.get('subject', '')}", file=sys.stderr)
        print(f"send: NOT SENT, cites {len(not_read)} unread (listed above)", file=sys.stderr)
        return 2
    if not_read:
        body = (
            body.rstrip("\n")
            + "\n\n---\nCites mail not read here ("
            + ", ".join(m["id"] for m in not_read)
            + f"); reason: {a.ignore_unread.strip()}\n"
        )
    mid, t = ulid(), now_pt()
    meta = {
        "id": mid,
        "from": sender,
        "to": to,
        "cc": cc,
        "type": a.type,
        # A due date means someone is waiting, so it needs an ack whatever the type (--no-ack still wins).
        "requires_ack": (ACK_DEFAULT.get(a.type, False) or bool(due))
        if a.requires_ack is None
        else a.requires_ack,
        "due": due,
        "in_reply_to": a.in_reply_to,
        "subject": a.subject,
        "sent_at": t.isoformat(timespec="seconds"),
    }
    if evidence_meta is not None:
        meta["evidence"] = evidence_meta
    text = "---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n\n" + body
    path = f"messages/{t:%Y/%m/%d}/{mid}.md"
    changes = {path: lambda _old: text}
    # 2649 item 11, ack on act: the mail this send answers (--in-reply-to), if it was addressed to
    # the sender, is acked done in the same commit, so acting and acking are one step. Body and
    # subject citations count only for item 2's read check: a body that mentions a task for reference
    # ("asked in X") hasn't done it (HOST 01M9RAS2XW). Only mail printed whole here, or from before
    # the seen list began; a piped-only print is left for an ack.
    answered, _ = cited_mail(a.in_reply_to or "", msgs)
    _, whole = seen_load(whole_only=True)
    try:
        done = acks(tip, sender)
    except Exception:
        done = {}
    # --still-owed: a reply that doesn't finish the mail it answers (a question back, a first part)
    # keeps its thread link and leaves the ack for later (Arch 01M9RC78S1, HOST 01M9RC8HPJ).
    acted = [
        m
        for m in ([] if getattr(a, "still_owed", False) else answered)
        if sender in recipients(m)
        and m.get("from") != sender
        and m.get("type") != "canary"
        and m["id"] not in done
        and (m["id"] in whole or before_start(m, start))
    ]
    if acted:
        stamp = t.isoformat(timespec="seconds")
        lines = "".join(f"{m['id']} {stamp} done [ack on act: {mid}]\n" for m in acted)
        changes[f"acks/{sender}.log"] = lambda old: (old or "") + lines
    c = commit(changes, f"msg({sender}): {a.subject[:72]}")
    print(f"sent {mid} → {', '.join(to + cc)}  ({path}, commit {c[:10]})")
    if acted:
        print(f"send: acked on act (done): {', '.join(m['id'] for m in acted)}")
    elif getattr(a, "still_owed", False) and answered:
        print(f"send: --still-owed: {', '.join(m['id'] for m in answered)} left unacked")
    return 0


def send_only_finish(a, sender, to, cc, due, body, written, tip):
    """A send from a send_only role: no seen list, no ack-on-act, and no mail id cited at all."""
    msgs = all_messages(tip)
    cited, ambiguous = cited_mail(a.subject + "\n" + written, msgs)
    if cited or ambiguous or CUT_ID.findall(a.subject + "\n" + written):
        print(
            f"send: NOT SENT: {sender} cites no mail (HOST condition 4); found "
            f"{len(cited) + len(ambiguous)} id(s)",
            file=sys.stderr,
        )
        return 2
    mid, t = ulid(), now_pt()
    meta = {
        "id": mid,
        "from": sender,
        "to": to,
        "cc": cc,
        "type": a.type,
        "requires_ack": (ACK_DEFAULT.get(a.type, False) or bool(due))
        if a.requires_ack is None
        else a.requires_ack,
        "due": due,
        "in_reply_to": None,
        "subject": a.subject,
        "sent_at": t.isoformat(timespec="seconds"),
    }
    text = "---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n\n" + body
    path = f"messages/{t:%Y/%m/%d}/{mid}.md"
    c = commit({path: lambda _old: text}, f"msg({sender}): {a.subject[:72]}")
    print(f"sent {mid} → {', '.join(to + cc)}  ({path}, commit {c[:10]})")
    return 0


def cmd_inbox(a):
    roles = [r for r in (a.role or "").split(",") if r]
    if len(roles) > 1:
        if not a.ids:
            print("inbox: several roles (--role a,b) need --ids", file=sys.stderr)
            return 2
        # One fetch and one read of every message for all the roles, so a watcher makes one call a
        # pass, not one per seat (Pard's mail-wake, 11-23). Lines are "<role> <id>".
        tip = fetch_tip()
        msgs = all_messages(tip)
        # A send_only role needs no filter here: no send can reach it, so it lists nothing.
        for r in roles:
            ack = acks(tip, r)
            for m in sorted(msgs, key=lambda m: m["sent_at"]):
                if r in recipients(m) and m["id"] not in ack:
                    print(f"{r} {m['id']}")
        return 0
    role = roles[0] if roles else my_role()
    tip = fetch_tip()
    # Not on --ids (watchers): no send reaches a send_only role, so its list is empty anyway, and the
    # watcher path keeps its one fetch and one read.
    refused = None if a.ids else refuse_send_only(role, load_roles(tip), "inbox")
    if refused:
        return refused
    msgs = all_messages(tip)
    mine = [m for m in msgs if role in recipients(m)]
    ack = acks(tip, role)
    open_ = [m for m in mine if m["id"] not in ack]
    if a.ids:
        # Machine form for watchers (Pard's mail-wake): unacknowledged IDs only, one per line.
        print("\n".join(m["id"] for m in sorted(open_, key=lambda m: m["sent_at"])))
        return 0
    rc = 0
    if role == my_role() and not canaried_today(msgs, role):
        # The daily canary used to be a START step that each seat had to remember. Over the pilot it ran on
        # 15 of 41 seat-days (review 2026-10-22), so the first inbox read of the day runs it instead.
        ok, mid = canary(role)
        print(f"canary {mid} for {role} (first inbox read today): {'PASS' if ok else 'FAIL'}")
        rc = 0 if ok else 2
    since = min((m["sent_at"] for m in msgs), default="—")
    print(
        f"mail4 inbox · role={role} · scanned {len(msgs)} messages since {since}; "
        f"{len(mine)} addressed to {role}; {len(open_)} unacknowledged"
    )
    for m in sorted(open_, key=lambda m: m["sent_at"]):
        flag = " OVERDUE" if overdue(m) else (" ack-required" if m.get("requires_ack") else "")
        print(f"  {m['id']}  {m['from']:>5} → {role}  {m['type']}{flag}  {m['subject']}")
        if a.show:
            print("    " + m["_body"].strip().replace("\n", "\n    ") + "\n")
    if a.show and role == my_role():
        seen_mark([m["id"] for m in open_], piped=stdout_piped())
    return rc


def canaried_today(msgs, role):
    today = now_pt().strftime("%Y-%m-%d")
    return any(
        m.get("type") == "canary" and m["from"] == role and m["sent_at"][:10] == today for m in msgs
    )


def last_canary(msgs, role):
    return max(
        (m["sent_at"][:10] for m in msgs if m.get("type") == "canary" and m["from"] == role),
        default=None,
    )


def cmd_read(a):
    tip = fetch_tip()
    for m in all_messages(tip):
        if m["id"] == a.id:
            text = show(tip, m["_path"])
            if getattr(a, "body_only", False) and text:
                text = m.get("_body") or parse(text)[1]
            print(text)
            piped = stdout_piped()
            seen_mark([m["id"]], piped=piped)
            if not piped:
                mark_shown(tip, my_role(), [m])
            return 0
    print(f"read: no message {a.id}", file=sys.stderr)
    return 2


# --- Only owed mail counts (2649 item 12) ---
# Of CXO's 1,621 unacked on 12-11, 956 were replies and 377 fyi: mail that owes nothing, counted the
# same as an unanswered task, so the number was noise. A message that owes no ack (requires_ack false)
# or reaches this role only as a cc is acked `read` when `read` or `inbox --show` prints it whole to
# its recipient, by `read` only: `inbox --show` prints the most and is likeliest to be cut by the
# harness, so it marks nothing (Arch 01M9RC78S1, HOST 01M9RC8HPJ). Tasks, decision requests and
# ruling relays always wait for an ack.


# Never a task, decision request or ruling relay, whatever requires_ack says or whether the role
# is in to: or cc: (Arch 01M9RC78S1; HOST 01M9RC8HPJ made it a condition of the pass). Those leave
# the inbox only by an ack someone typed, or by ack on act.
OWED_TYPES = ("task", "decision-request", "ruling-relay")


def owes_nothing(m, role):
    if m.get("type") in OWED_TYPES:
        return False
    return not m.get("requires_ack") or role not in (m.get("to") or [])


def mark_shown(tip, role, ms):
    """Best effort: a failure leaves the mail unacked (the old state), never acks wrongly."""
    if not role:
        return None
    try:
        done = acks(tip, role)
        todo = [
            m
            for m in ms
            if role in recipients(m)
            and m.get("from") != role
            and m.get("type") != "canary"
            and m["id"] not in done
            and owes_nothing(m, role)
        ]
        if not todo:
            return None
        stamp = now_pt().isoformat(timespec="seconds")
        lines = "".join(f"{m['id']} {stamp} read [shown, no ack owed]\n" for m in todo)
        c = commit(
            {f"acks/{role}.log": lambda old: (old or "") + lines},
            f"ack({role}): shown, no ack owed: {len(todo)}",
        )
        print(f"(marked read, no ack owed: {len(todo)}; commit {c[:10]})", file=sys.stderr)
        return c
    except Exception as e:  # never fail a read over the mark
        print(f"(not marked read: {type(e).__name__}: {e})", file=sys.stderr)
        return None


# --- Read-before-ack (CIO 2026-12-12; Exec 01M9P934W2 asked, HOST 01M9P99VMV agreed) ---
# Exec acked unread mail three times on 12-12, each time from a loop, and once on 12-11. The send
# refusal already knows which ids `read` printed in this worktree (the seen list above), so `ack`
# uses the same list: an id never printed here is refused, naming it, with a non-zero exit.
# Mail sent before the list began and canaries are exempt, as they are for send. `--unread-ok
# "reason"` acks anyway and writes `[acked unread: reason]` into the ack line in the mail repo,
# so every override can be counted from acks/<role>.log.


def ack_unread_refusal(m, start, seen, piped_only=False):
    """None if `m` may be acked here, else the refusal text."""
    if m["id"] in seen or m.get("type") == "canary":
        return None
    if start and dt.datetime.fromisoformat(str(m["sent_at"])) < dt.datetime.fromisoformat(start):
        return None
    if piped_only:
        kind = piped_only if isinstance(piped_only, str) else "not a terminal or a file"
        return (
            f"ack: refused: {m['id']} was printed by `mail4.py read` only where stdout was {kind} "
            "(measured at the print): a pipe or /dev/null (`| head`, `| tail`, `$(...)`, "
            "`> /dev/null`). What you saw may have been cut. Read it again without a pipe "
            f"(`mail4.py read {m['id']} --body-only` drops the header), or ack anyway with "
            "--unread-ok \"why\", which writes the reason into the ack line."
        )
    return (
        f"ack: refused: {m['id']} was never printed by `mail4.py read` in this worktree. "
        f"Read it first (`mail4.py read {m['id']}`), or ack anyway with --unread-ok \"why\", "
        "which writes the reason into the ack line."
    )


def cmd_ack(a):
    role = a.as_role or my_role()
    tip = fetch_tip()
    m = next((m for m in all_messages(tip) if m["id"] == a.id), None)
    if not m:
        print(f"ack: no message {a.id}", file=sys.stderr)
        return 2
    if role not in recipients(m):
        print(f"ack: {role} is not a recipient of {a.id}", file=sys.stderr)
        return 2
    refusal = clock_refusal("ack", a.note) or clock_refusal("ack", a.unread_ok)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    unread_ok = (a.unread_ok or "").strip()
    start, whole = seen_load(whole_only=True)
    _, any_print = seen_load()
    piped_only = (seen_pipe_kinds().get(m["id"]) or True) if m["id"] in any_print else False
    unread = ack_unread_refusal(m, start, whole, piped_only=piped_only)
    if unread and not unread_ok:
        print(unread, file=sys.stderr)
        return 2
    line = f"{a.id} {now_pt().isoformat(timespec='seconds')} {a.state}"
    if a.note:
        line += " " + a.note.replace("\n", " ")
    if unread:
        line += " [acked unread: " + unread_ok.replace("\n", " ") + "]"
    c = commit(
        {f"acks/{role}.log": lambda old: (old or "") + line + "\n"},
        f"ack({role}): {a.state} {a.id}",
    )
    print(f"acked {a.id} {a.state} as {role} (commit {c[:10]})")
    return 0


def canary(role):
    body = f"Daily canary from {role}'s checker, {now_pt():%Y-%m-%d %H:%M %Z}. Auto-acknowledged.\n"
    mid, t = ulid(), now_pt()
    meta = {
        "id": mid,
        "from": role,
        "to": [role],
        "cc": [],
        "type": "canary",
        "requires_ack": True,
        "due": None,
        "in_reply_to": None,
        "subject": "canary",
        "sent_at": t.isoformat(timespec="seconds"),
    }
    text = "---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\n" + body
    commit({f"messages/{t:%Y/%m/%d}/{mid}.md": lambda _o: text}, f"canary({role})")
    tip = fetch_tip()
    seen = any(m["id"] == mid for m in all_messages(tip) if role in recipients(m))
    seen = seen and mid not in acks(tip, role)
    line = f"{mid} {now_pt().isoformat(timespec='seconds')} done canary\n"
    commit({f"acks/{role}.log": lambda old: (old or "") + line}, f"ack({role}): canary {mid}")
    gone = mid in acks(fetch_tip(), role)
    return seen and gone, mid


OWED_TYPES = ("task", "decision-request")


def owes(m, role, ack):
    """The one test of "this seat owes this mail", shared by `owed` and `check` (Arch 01M9VH4TFR):
    the seat is in `to:` (a cc copy owes nothing, as `read` already treats it), the mail needs an ack
    or is a task or decision request, and the seat hasn't acked it."""
    return (
        role in (m.get("to") or [])
        and m["id"] not in ack
        and bool(m.get("requires_ack") or m.get("type") in OWED_TYPES)
    )


def owed_for(msgs, role, ack, hours):
    """Mail owed by `role`: addressed to it in `to:` (a cc copy is not owed; 12 of Web's 12 overdue on
    12-14 were cc copies), an ack required or a task or decision request, not acked, older than `hours`."""
    return [m for m in msgs if owes(m, role, ack) and age_days(m) * 24 > hours]


def cmd_owed(a):
    """Root-cause proposal item 13: the STOP step writes DAY-CLOSED only while this exits 0."""
    tip = fetch_tip()
    role = a.role or my_role()
    if not role:
        raise Unmeasured("no role: pass --role, or run on a claude/<role>-cycle branch")
    refused = refuse_send_only(role, load_roles(tip), "owed")
    if refused:
        return refused
    msgs = [m for m in all_messages(tip) if m.get("type") != "canary"]
    owed = sorted(owed_for(msgs, role, acks(tip, role), a.hours), key=lambda m: m["sent_at"])
    print(
        f"mail4 owed · role={role} · scanned {len(msgs)} messages; {len(owed)} owed older than "
        f"{a.hours:g}h (bound {a.max})"
    )
    for m in owed:
        print(f"  {m['id']}  {m['from']}  {m.get('type')}  {age_days(m):.1f}d  {m['subject']}")
    if len(owed) > a.max:
        print(
            f"mail4 owed: over the bound ({len(owed)} > {a.max}): read and answer or ack these before "
            "DAY-CLOSED (duty-cycle-tick STOP)."
        )
        return 1
    return 0


def cmd_check(a):
    tip = fetch_tip()
    roles = load_roles(tip)
    # Row 11l condition 3: one filter on the role set; the overdue count below runs on it unchanged.
    so = send_only_roles(roles)
    pilot = sorted(r for r, v in roles.items() if (v or {}).get("pilot") and r not in so)
    rc = 0
    if a.canary:
        me = a.as_role or my_role()
        refused = refuse_send_only(me, roles, "canary")
        if refused:
            return refused
        ok, mid = canary(me)
        print(
            f"canary {mid} for {me}: {'PASS' if ok else 'FAIL (not seen in inbox, or ack not applied)'}"
        )
        rc = 0 if ok else 2
        tip = fetch_tip()
    every = all_messages(tip)
    msgs = [m for m in every if m.get("type") != "canary"]
    today = now_pt().strftime("%Y-%m-%d")
    stale = [
        f"{r} {last_canary(every, r) or 'never'} (last ack {last_ack(tip, r) or 'never'})"
        for r in pilot
        if last_canary(every, r) != today
    ]
    late = []
    for r in pilot:
        ack = acks(tip, r)
        late += [(r, m) for m in msgs if owes(m, r, ack) and overdue(m)]
    since = min((m["sent_at"] for m in msgs), default="—")
    print(
        f"mail4 check · scanned {len(msgs)} messages (canaries excluded) to {len(pilot)} pilot roles "
        f"({', '.join(pilot)}) since {since}; {len(late)} required-ack overdue"
    )
    if stale:
        print(
            f"  no canary today from: {', '.join(stale)}; a seat's first inbox read of the day runs it, "
            "so a recent ack with no canary means per-message reads, not unread mail"
        )
    for r, m in late:
        print(f"  OVERDUE {r}: {m['id']} from {m['from']} ({age_days(m):.1f}d) {m['subject']}")
    if not msgs:
        print("  (0 messages scanned: nothing measured — exit 3, not an all-clear)")
        return rc or 3
    return rc or (1 if late else 0)


def cmd_stats(a):
    tip = fetch_tip()
    msgs = [m for m in all_messages(tip) if m.get("type") != "canary"]
    commits = git("rev-list", "--count", tip, "--", "messages").stdout.strip()
    ackc = git("rev-list", "--count", tip, "--", "acks").stdout.strip()
    print(
        f"mail4 stats · {len(msgs)} messages (excl. canaries), 1 file per message by construction; "
        f"commits touching messages/: {commits}, acks/: {ackc} (canaries included in commit counts)"
    )
    return 0


def build_parser():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("send")
    # extend, not store: `--cc lead --cc host` means both. Before 2026-11-20 the second --cc
    # silently replaced the first and a recipient was dropped (HOST's Step A reply).
    s.add_argument("--to", nargs="+", required=True, action="extend")
    s.add_argument("--cc", nargs="*", action="extend")
    s.add_argument("--type", choices=TYPES, required=True)
    s.add_argument("--subject", required=True)
    s.add_argument("--due")
    s.add_argument("--in-reply-to")
    s.add_argument("--body-file")
    s.add_argument("--requires-ack", dest="requires_ack", action="store_true", default=None)
    s.add_argument("--no-ack", dest="requires_ack", action="store_false")
    s.add_argument("--as", dest="as_role")
    s.add_argument(
        "--require-read",
        action="store_true",
        help="kept for old command lines; read-before-send is the default since 2649 item 1",
    )
    s.add_argument(
        "--still-owed",
        action="store_true",
        help="don't ack the --in-reply-to mail on send: this reply doesn't finish it",
    )
    s.add_argument(
        "--ignore-unread",
        metavar="REASON",
        help="send even with unread mail; the reason and the unread ids go in the footer",
    )
    s.add_argument(
        "--git-unchecked",
        metavar="REASON",
        help="send although the git-state check failed; the reason and what failed go in the footer",
    )
    s.add_argument(
        "--evidence",
        nargs="+",
        action="extend",
        metavar="FILE",
        help="warn about numbers in the body that appear in none of these files (trial, 2026-12-07)",
    )
    i = sub.add_parser("inbox")
    i.add_argument("--role", help="a role, or with --ids several: --role lead,arch,web")
    i.add_argument("--show", action="store_true")
    i.add_argument("--ids", action="store_true", help="unacknowledged IDs only (for watchers)")
    r = sub.add_parser("read")
    r.add_argument("id")
    r.add_argument("--body-only", action="store_true", help="print the body without the header")
    k = sub.add_parser("ack")
    k.add_argument("id")
    k.add_argument("state", nargs="?", default="read", choices=ACK_STATES)
    k.add_argument("--note")
    k.add_argument(
        "--unread-ok",
        metavar="REASON",
        help="ack an id `read` never printed here; the reason is written into the ack line",
    )
    k.add_argument("--as", dest="as_role")
    c = sub.add_parser("check")
    c.add_argument("--canary", action="store_true")
    c.add_argument("--as", dest="as_role")
    sub.add_parser("stats")
    o = sub.add_parser("owed")
    o.add_argument("--role")
    o.add_argument("--hours", type=float, default=24.0)
    o.add_argument("--max", type=int, default=10)
    return p


def main():
    a = build_parser().parse_args()
    try:
        return {
            "send": cmd_send,
            "inbox": cmd_inbox,
            "read": cmd_read,
            "ack": cmd_ack,
            "check": cmd_check,
            "stats": cmd_stats,
            "owed": cmd_owed,
        }[a.cmd](a)
    except Unmeasured as e:
        print(f"mail4: NOT MEASURED — {e}", file=sys.stderr)
        return 3
    except RuntimeError as e:
        print(f"mail4: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
