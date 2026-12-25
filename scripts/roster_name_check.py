#!/usr/bin/env python3
"""Refuse a commit whose added lines name an outside person on the private roster (issue 2599).

CLAUDE.md rule 8 says no outside person's name, address or account goes into this public repo.
This check enforces it at commit time without any seat holding the names: HOST keeps the roster and
builds a file of SALTED HASHES from it (`--build`); the check hashes each word of each staged added
line with the same salt and looks for it in that set. A seat can read the hash file and learn
nothing from it. Design: HOST 01M9EWT3NN, CIO 01M9EX7RYN, placed by PPM as 2599 (2026-12-09).

What matches (HOST's scope rule, to keep common first names from stopping ordinary prose):
- `tokens`: whole words that identify on their own (email addresses, account usernames);
- `pairs`: two consecutive words ("first last");
- `context_first`: a first name, but only on a line that also carries a context word
  (tester, invite, alpha, beta, waitlist, roster, cohort, redeem by default).

A refusal names the path and line number and says a word matched; it NEVER prints the word, so
nothing lands in a log. Override, for a false stop: set PIPER_ROSTER_OVERRIDE="<why>" on the commit.
The override is logged (time, branch, how many lines, the reason; no words) in the git common dir's
piper-roster-override.log, which is CIO's to read.

What the hashes do and don't do (HOST and Arch, 2026-12-09): they keep the names out of this hook,
its output and its log. They are not a secrecy boundary. The salt sits in the same file, every seat
runs as the same user, and names are low-entropy, so a seat that guesses a candidate (a common first
name most easily) can confirm it. That suits the threat this guards, a seat writing a name by
accident. The plain list stays HOST's alone, and the strong sets (addresses, usernames, full names)
are the ones to rely on, which is why first names match only beside a context word. Standard
library only (Arch): a third-party import would become exit 3, a silent pass-through, on a seat
without the venv.

File NAMES (2598, 12-13): a file the commit adds or renames is also checked by its path, read as words, under
the same three rules; a rename stops only for a match the old name did not have. A refusal prints the folder and the
file's position, never the name (the name is the word).

Only NEW matches stop a commit (12-10): an added line counts if it carries a list entry that the same
file's removed lines in the change didn't. Two limits, stated by HOST: it is per file, so a listed word
already on a removed line can be re-added on another line of that file without stopping (narrow: the
removed line must carry the exact same entry; for a regenerated file it is the point); and text moved
between files counts as new in the destination, which is right.

Exit codes: 0 clean, skipped or overridden; 1 refused; 3 could not run (bad hash file). The caller
(.claude/hooks/check-branch.sh) blocks only on 1, so a broken check never blocks a commit; it says so.

Hash file: PIPER_ROSTER_HASHES, default ~/.piper-shared/roster-name-hashes-secret.json (HOST's, mode
0600; the name sits under the fleet's *secret* Read deny, HOST 01M9K4T8C5, 2026-12-11).
No file means "not checked", printed once per commit, not silence.

Concept: docs/internal/operations/hooks-registry.md (the check-branch.sh row)

HOST builds it from a private plain list (JSON with the same three keys, plain lowercase strings):
    scripts/roster_name_check.py --build PLAIN.json --out ~/.piper-shared/roster-name-hashes-secret.json
"""

import argparse
import datetime
import difflib
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

DEFAULT_FILE = Path.home() / ".piper-shared" / "roster-name-hashes-secret.json"
CONTEXT_WORDS = ("tester", "invite", "alpha", "beta", "waitlist", "roster", "cohort", "redeem")
EMAIL = re.compile(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}")
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
TOKEN = re.compile(r"[\w.+-]+", re.UNICODE)
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def digest(salt, text):
    return hashlib.sha256(f"{salt}:{text}".encode()).hexdigest()


def load(path):
    data = json.loads(Path(path).read_text())
    salt = data["salt"]
    if not isinstance(salt, str) or len(salt) < 16:
        raise ValueError("salt missing or short")
    return {
        "salt": salt,
        "tokens": set(data.get("tokens", [])),
        "pairs": set(data.get("pairs", [])),
        "context_first": set(data.get("context_first", [])),
        "context_words": tuple(data.get("context_words", CONTEXT_WORDS)),
    }


CONTEXT_WINDOW = 8  # words either side of a context word (HOST 01M9GS1NBR)


def token_candidates(low):
    """Every string a lowercased line offers to the `tokens` list: the single place that defines
    it, so --add can check that a term could ever be found (Arch 01MAD3HFW6, 12-21)."""
    candidates = set(EMAIL.findall(low))
    for tok in TOKEN.findall(low):
        tok = tok.strip(".+-")
        if tok:
            candidates.add(tok)
            candidates.update(p for p in re.split(r"[._+-]", tok) if p)
    return candidates


def line_hits(line, h):
    """The set of list entries this line matches, as their digests. Never the words themselves.

    Tokens and two-word pairs count anywhere on the line. A first name counts only within
    CONTEXT_WINDOW words of a context word, so a long generated line (a whole calendar as one JSON
    line) doesn't match a common first name far from any "tester" (HOST, 12-10)."""
    low = line.lower()
    salt = h["salt"]
    hits = set()
    candidates = token_candidates(low)
    for c in candidates:
        d = digest(salt, c)
        if d in h["tokens"]:
            hits.add("t:" + d)
    words = WORD.findall(low)
    if h["pairs"]:
        for a, b in zip(words, words[1:], strict=False):
            d = digest(salt, f"{a} {b}")
            if d in h["pairs"]:
                hits.add("p:" + d)
    if h["context_first"]:
        ctx = [i for i, w in enumerate(words) if w.startswith(h["context_words"])]
        for i in ctx:
            for w in words[max(0, i - CONTEXT_WINDOW) : i + CONTEXT_WINDOW + 1]:
                d = digest(salt, w)
                if d in h["context_first"]:
                    hits.add("c:" + d)
    return hits


def line_matches(line, h):
    """True when a word of this line is on the list. Never returns or prints the word."""
    return bool(line_hits(line, h))


def _parse_diff(out):
    """Yield (sign, path, line_number, text) for added (+) and removed (-) lines."""
    path, n = None, 0
    for raw in out.splitlines():
        if raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else None
            continue
        if raw.startswith("--- "):
            continue
        m = HUNK.match(raw)
        if m:
            n = int(m.group(1))
            continue
        if not path:
            continue
        if raw.startswith("+"):
            yield "+", path, n, raw[1:]
            n += 1
        elif raw.startswith("-"):
            yield "-", path, None, raw[1:]


def staged_diff_lines(cwd=None):
    out = subprocess.run(
        ["git", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--diff-filter=d"],
        capture_output=True,
        text=True,
        cwd=cwd,
        errors="replace",
    ).stdout
    yield from _parse_diff(out)


def _git_at(repo, cwd):
    """The git command prefix: `git -C REPO` when the files and the repo differ (mail-send.sh's clone
    mode, 2600 step 4: Arch, the repo is named by argument, never by working directory), else plain
    `git` run in CWD."""
    return (["git", "-C", str(repo)], None) if repo else (["git"], cwd)


def diff_lines_against(ref, paths, cwd=None, repo=None):
    """Lines the working-tree copies of PATHS add and remove over REF (mail-send.sh builds commits with
    commit-tree, so no git hook sees them; it calls this instead). A path absent at REF is new: every
    line counts as added. A path absent on disk (the delete half of a move) adds nothing. With REPO,
    the files are read under CWD and REF is read in REPO (the two differ in clone mode)."""
    base = Path(cwd or ".")
    git, gcwd = _git_at(repo, cwd)
    for p in paths:
        f = base / p
        if not f.is_file():
            continue
        at_ref = (
            subprocess.run(
                git + ["cat-file", "-e", f"{ref}:{p}"], capture_output=True, cwd=gcwd
            ).returncode
            == 0
        )
        if not at_ref:
            for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                yield "+", p, i, line
            continue
        if repo:
            old = subprocess.run(
                git + ["show", f"{ref}:{p}"], capture_output=True, text=True, errors="replace"
            ).stdout.splitlines()
            new = f.read_text(errors="replace").splitlines()
            udiff = difflib.unified_diff(old, new, f"a/{p}", f"b/{p}", n=0, lineterm="")
            yield from _parse_diff("\n".join(udiff))
            continue
        out = subprocess.run(
            ["git", "diff", ref, "-U0", "--no-color", "--no-ext-diff", "--", p],
            capture_output=True,
            text=True,
            cwd=cwd,
            errors="replace",
        ).stdout
        yield from _parse_diff(out)


def staged_new_paths(cwd=None):
    """(path, old_path or None) for each file the staged change adds or renames. Read with -z, so a
    non-ASCII name arrives as itself (not as octal escapes that never match) and a tab or newline in a
    name cannot split a row."""
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-status", "-M", "-z", "--no-color", "--no-ext-diff"],
        capture_output=True,
        text=True,
        cwd=cwd,
        errors="replace",
    ).stdout
    f = out.split("\0")
    i = 0
    while i < len(f) and f[i]:
        status = f[i]
        if status.startswith("R") and i + 2 < len(f):
            yield f[i + 2], f[i + 1]
            i += 3
        else:
            if status == "A" and i + 1 < len(f):
                yield f[i + 1], None
            i += 2


def safe_folder(path, h):
    """The deepest folder above PATH whose own name carries no match, to show in a refusal: the
    folder may itself be named for the person, and a refusal never prints the word."""
    d = os.path.dirname(path)
    while d and path_hits(d, h):
        d = os.path.dirname(d)
    return d or "."


def path_hits(path, h):
    """Roster matches in a file's NAME. The path is read as words (separators become spaces), so
    `alpha-tester-profile-<first>-<initial>.md` meets the same rules as a line of text (2598)."""
    return line_hits(re.sub(r"[/_.\-]+", " ", path), h)


def check_names(h, cwd=None, against=None, paths=None, repo=None):
    """Paths of NEW files whose name carries a roster match; for a rename, a match the old name did
    not already have. Never returns the word. (2598: five tester profiles carried a name in the
    filename, which the line check cannot see.)"""
    out = []
    if against:
        git, gcwd = _git_at(repo, cwd)
        for p in paths or []:
            known = (
                subprocess.run(
                    git + ["cat-file", "-e", f"{against}:{p}"], capture_output=True, cwd=gcwd
                ).returncode
                == 0
            )
            if not known and path_hits(p, h):
                out.append(p)
        return out
    for new, old in staged_new_paths(cwd):
        if path_hits(new, h) - (path_hits(old, h) if old else set()):
            out.append(new)
    return out


def check(h, cwd=None, against=None, paths=None, repo=None):
    """(path, line) for each added line that brings a NEW match: one the same file's removed lines in
    this change did not already carry. A regenerated line that keeps an old row passes; a row that adds
    a listed name stops (Docs' calendar view, 12-10)."""
    lines = list(
        diff_lines_against(against, paths, cwd, repo) if against else staged_diff_lines(cwd)
    )
    removed = {}
    for sign, p, _, text in lines:
        if sign == "-":
            removed.setdefault(p, set()).update(line_hits(text, h))
    out = []
    for sign, p, n, text in lines:
        if sign == "+" and line_hits(text, h) - removed.get(p, set()):
            out.append((p, n))
    return out


def log_override(reason, count, cwd=None):
    common = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True, cwd=cwd
    ).stdout.strip()
    branch = subprocess.run(
        ["git", "branch", "--show-current"], capture_output=True, text=True, cwd=cwd
    ).stdout.strip()
    base = Path(cwd or ".") / common if common and not os.path.isabs(common) else Path(common)
    stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    reason = " ".join(reason.split())
    with open(base / "piper-roster-override.log", "a") as f:
        f.write(f"ts={stamp} branch={branch} lines={count} reason={reason}\n")


def build(plain_path, out_path):
    plain = json.loads(Path(plain_path).read_text())
    salt = secrets.token_hex(16)

    def hashed(key):
        return sorted({digest(salt, " ".join(str(v).lower().split())) for v in plain.get(key, [])})

    data = {
        "version": 1,
        "salt": salt,
        "tokens": hashed("tokens"),
        "pairs": hashed("pairs"),
        "context_first": hashed("context_first"),
        "context_words": list(plain.get("context_words", CONTEXT_WORDS)),
    }
    out = Path(out_path)
    out.write_text(json.dumps(data, indent=1) + "\n")
    os.chmod(out, 0o600)
    print(
        f"wrote {out}: {len(data['tokens'])} tokens, {len(data['pairs'])} pairs, "
        f"{len(data['context_first'])} context first names (hashes only)"
    )


def add_term(term_path, hashes_path, kind="tokens"):
    """HOST only: add one term from a private one-line file to an existing hash file (2063, 12-21).

    Reads the term file, hashes the term with the hash file's own salt, adds the digest to
    `kind` ("tokens", or "pairs" for two words) and writes the file back at mode 0600. It prints
    only the counts, never the term or a digest. The term file is left for HOST to delete."""
    term = " ".join(Path(term_path).read_text().lower().split())
    if not term:
        raise ValueError("term file is empty")
    if kind not in ("tokens", "pairs"):
        raise ValueError("kind must be tokens or pairs")
    if (len(term.split()) == 2) != (kind == "pairs") or len(term.split()) > 2:
        raise ValueError("tokens take one word, pairs take two")
    # A term the check's own readers can never produce would sit in the list matching nothing,
    # and the guard would look armed for it (Arch 01MAD3HFW6): refuse it, naming only the rule.
    if kind == "tokens" and term not in token_candidates(term):
        raise ValueError("term cannot be matched as a token by the check")
    if kind == "pairs" and WORD.findall(term) != term.split():
        raise ValueError("term cannot be matched as a pair by the check")
    data = json.loads(Path(hashes_path).read_text())
    salt = data["salt"]
    if not isinstance(salt, str) or len(salt) < 16:
        raise ValueError("salt missing or short")
    before = len(data.get(kind, []))
    data[kind] = sorted(set(data.get(kind, [])) | {digest(salt, term)})
    out = Path(hashes_path)
    out.write_text(json.dumps(data, indent=1) + "\n")
    os.chmod(out, 0o600)
    print(
        f"{kind}: {before} before, {len(data[kind])} after (hashes only; the term is not printed)"
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--staged", action="store_true", help="check the staged change (the default)")
    ap.add_argument("--against", metavar="REF", help="check PATHS on disk against REF instead")
    ap.add_argument("paths", nargs="*", help="with --against: the paths to check")
    ap.add_argument(
        "--repo",
        help="with --against: read REF in this repo; the paths stay under the working directory",
    )
    ap.add_argument("--hashes", default=os.environ.get("PIPER_ROSTER_HASHES", str(DEFAULT_FILE)))
    ap.add_argument("--build", metavar="PLAIN_JSON", help="HOST only: build the hash file")
    ap.add_argument("--out", help="with --build: where to write the hash file")
    ap.add_argument("--add", metavar="TERM_FILE", help="HOST only: add one term from a file")
    ap.add_argument("--kind", default="tokens", help="with --add: tokens (one word) or pairs")
    args = ap.parse_args(argv)

    if args.build:
        if not args.out:
            ap.error("--build needs --out")
        build(args.build, args.out)
        return 0

    if args.add:
        try:
            add_term(args.add, args.hashes, args.kind)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
            print(
                f"roster check --add failed ({type(e).__name__}); nothing changed.", file=sys.stderr
            )
            return 3
        return 0

    if not Path(args.hashes).exists():
        print(f"roster check: no hash file at {args.hashes}; names NOT checked.", file=sys.stderr)
        return 0
    try:
        h = load(args.hashes)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(
            f"roster check could not run ({type(e).__name__}); names NOT checked.", file=sys.stderr
        )
        return 3

    hits = check(h, against=args.against, paths=args.paths, repo=args.repo)
    # A file name that matches IS the word, so the refusal names the folder and the position, not the path.
    hits += [
        (safe_folder(p, h), -i)
        for i, p in enumerate(
            check_names(h, against=args.against, paths=args.paths, repo=args.repo), 1
        )
    ]
    if not hits:
        return 0
    override = os.environ.get("PIPER_ROSTER_OVERRIDE", "").strip()
    if override:
        log_override(override, len(hits))
        print(
            f"roster check: {len(hits)} line(s) match the private list; committed under "
            "PIPER_ROSTER_OVERRIDE, and the override is logged.",
            file=sys.stderr,
        )
        return 0
    print(
        "BLOCKED (rule 8, issue 2599): a word on these staged lines or file names matches the private",
        file=sys.stderr,
    )
    print("roster of outside people. The word is not shown here, on purpose.", file=sys.stderr)
    for p, n in hits:
        print(
            f"  {p}:{n}" if n > 0 else f"  a new file's NAME, number {-n} in folder {p}/",
            file=sys.stderr,
        )
    print(
        'Use a role label instead ("an alpha tester"). If this is a false stop, commit with\n'
        'PIPER_ROSTER_OVERRIDE="<why>"; the override is logged for CIO.',
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
