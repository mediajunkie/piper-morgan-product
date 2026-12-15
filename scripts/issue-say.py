#!/usr/bin/env python3
"""issue-say.py: the one route for `gh issue comment` and `gh issue close` (root-cause proposal item 8).

Concept: docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md (item 8);
the hook that refuses the raw commands is `.claude/hooks/guard-issue-say.sh`.

An issue comment is a public record, and 10 of the 279 slips in the proposal's inventory were
claims in issue comments and closes that weren't so when written. mail4 already checks what a mail
says; this runs the same checks on what an issue comment says, then posts it:

- the git-state check: a commit hash must resolve, a branch named as on origin must be there, and
  a placeholder where a hash should be is refused. `--git-unchecked REASON` posts anyway, with the
  reason and what failed in a footer, as mail4 does;
- an elided mail id (`01M9…`) is refused: cite one in full or by its first 10 characters;
- an estimated minute outside backticks is refused (the clock rule);
- a credential-shaped string is refused, by `scripts/secret_shapes.py`, the repo's one list
  (HOST 01M9VKCJ99); the refusal names it masked, never whole;
- an issue on the unserved-security list is refused, comment or close, unless `--served SHA`
  names a commit on origin/main (CLAUDE.md hard rule 9; HOST 01M9VMWAR0). The list is
  `~/.piper-shared/unserved-security-issues-secret.txt`: issue numbers only, one per line, mode 600,
  never in git. The seat that files the neutral issue adds the number; the seat that writes the
  full account once served removes it. On main is merged, not yet on beta: the seat checks beta's
  /health git_sha before writing the account (Arch 01M9VNXSAE). Missing or unreadable: one note, and the post goes on;
- `--evidence FILE ...` warns about each number in the body found in none of the files (the
  numbers trial, mail4's; a warning, never a refusal).

Usage:
  scripts/issue-say.py comment N --body-file F [--repo OWNER/NAME] [--git-unchecked "why"] [--evidence F ...]
  scripts/issue-say.py close N [--body-file F] [--reason completed|"not planned"] [...the same flags]
  `--served SHA` on an issue on the unserved list: the fix is served at SHA, an ancestor of origin/main.
  `--dry-run` runs the checks and prints the gh command without posting.

Exit codes: 0 posted (or dry run passed); 1 gh failed; 2 refused or bad input.
"""

import argparse
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import secret_shapes  # noqa: E402  the repo's one list of credential shapes (HOST 01M9VKCJ99)

REPO_DEFAULT = "mediajunkie/piper-morgan-product"
# Private, on the machine; never in git (HOST 01M9VMWAR0). Numbers only, one per line.
UNSERVED_LIST = Path.home() / ".piper-shared" / "unserved-security-issues-secret.txt"


def read_unserved(path=None):
    """(issue numbers, note): one plain read. A missing or unreadable list is (None, note): fail open."""
    path = Path(path or UNSERVED_LIST)
    try:
        text = path.read_text()
    except OSError:
        return None, "the unserved-security list was not read (missing or unreadable); not checked"
    return {int(w) for w in text.split() if w.isdigit()}, None


def served_on_main(sha):
    """(True, full sha) when ``sha`` is a commit that is an ancestor of origin/main here, else (False, why)."""
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", sha):
        return False, f"{sha!r} is not a commit sha (7 to 40 hex characters)"
    repo = str(HERE.parent)
    r = subprocess.run(
        ["git", "-C", repo, "rev-parse", "--verify", "-q", f"{sha}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return False, f"{sha} is not a commit here"
    full = r.stdout.strip()
    r = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", full, "origin/main"])
    if r.returncode != 0:
        return False, f"{sha} is not on origin/main here (fetch first if it just landed)"
    return True, full


def load_mail4():
    spec = importlib.util.spec_from_file_location("mail4_for_issue_say", HERE / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def credential_shapes(body):
    """Masked forms of each credential-shaped string in ``body`` (never the string itself)."""
    found = []
    for pat in (secret_shapes.PREFIXED_KEY, secret_shapes.EXTRA_KEY):
        for m in pat.finditer(body):
            k = m.group(0)
            if not secret_shapes.is_identifier(k):
                masked = f"{k[:4]}…{k[-4:]}"
                if masked not in found:
                    found.append(masked)
    return found


def problems_in(m4, body):
    """(refusals, git_problems, notes): what stops the post outright, what --git-unchecked may pass, what wasn't checked."""
    refusals, notes = [], []
    clock = m4.clock_refusal("issue-say", body)
    if clock:
        refusals.append(clock)
    keys = credential_shapes(body)
    if keys:
        refusals.append(
            f"issue-say: the body holds {len(keys)} credential-shaped string(s) "
            f"({', '.join(keys)}). An issue is public: mask it as `ABCD…WXYZ` (CLAUDE.md hard rule 3)."
        )
    cut = m4.CUT_ID.findall(body)
    if cut:
        refusals.append(
            f"issue-say: elided mail id(s) {', '.join(sorted(set(cut)))}. Cite a mail id in full or by "
            "its first 10 characters, never cut with an ellipsis."
        )
    try:
        git_problems, notes = m4.git_state_problems(body)
    except Exception as e:  # fail open, as mail4 does: a broken check never stops the post
        git_problems, notes = [], [f"git-state check failed ({type(e).__name__}: {e}); not checked"]
    return refusals, git_problems, notes


def build_parser():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("action", choices=("comment", "close"))
    p.add_argument("number", type=int)
    p.add_argument("--body-file")
    p.add_argument("--repo", default=REPO_DEFAULT)
    p.add_argument("--reason", choices=("completed", "not planned"))
    p.add_argument("--git-unchecked", metavar="REASON")
    p.add_argument("--evidence", nargs="+", action="extend", metavar="FILE")
    p.add_argument("--served", metavar="SHA")
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv=None, run=subprocess.run, m4=None):
    a = build_parser().parse_args(argv)
    if a.action == "comment" and not a.body_file:
        print("issue-say: comment needs --body-file", file=sys.stderr)
        return 2
    if a.git_unchecked is not None and not a.git_unchecked.strip():
        print(
            "issue-say: --git-unchecked needs a reason, which goes in the footer", file=sys.stderr
        )
        return 2
    body = ""
    if a.body_file:
        try:
            body = Path(a.body_file).read_text()
        except OSError as e:
            print(f"issue-say: --body-file: {e}", file=sys.stderr)
            return 2
        if not body.strip():
            print("issue-say: empty body", file=sys.stderr)
            return 2
    unserved, note = read_unserved()
    if note:
        print(f"issue-say: note: {note}", file=sys.stderr)
    if unserved and a.number in unserved:
        # Name the rule, never the issue's subject (HOST 01M9VMWAR0, point 5).
        if not a.served:
            print(
                f"issue-say: NOT POSTED: issue {a.number} is on the unserved-security list. Nothing "
                "about it goes in public until the fix is served (CLAUDE.md hard rule 9): post with "
                "--served SHA once the fix is on origin/main, and take the number off the list when "
                "the full account is written. On main is merged, not served: before the full account, "
                "check that beta's /health git_sha includes it (Arch 01M9VNXSAE).",
                file=sys.stderr,
            )
            return 2
        ok, why = served_on_main(a.served)
        if not ok:
            print(
                f"issue-say: NOT POSTED: --served: {why} (CLAUDE.md hard rule 9).", file=sys.stderr
            )
            return 2
        if body:
            body = body.rstrip("\n") + f"\n\n---\nServed at `{why[:10]}`.\n"
    elif a.served:
        print(
            f"issue-say: note: --served ignored; issue {a.number} is not on the list",
            file=sys.stderr,
        )
    m4 = m4 or load_mail4()
    if body:
        refusals, git_problems, notes = problems_in(m4, body)
        for n in notes:
            print(f"issue-say: note: {n}", file=sys.stderr)
        if refusals:
            for r in refusals:
                print(r, file=sys.stderr)
            print("issue-say: NOT POSTED.", file=sys.stderr)
            return 2
        if git_problems and a.git_unchecked is None:
            print(
                "issue-say: NOT POSTED (git-state check): the body names git state that isn't so here:",
                file=sys.stderr,
            )
            for p in git_problems:
                print(f"  {p}", file=sys.stderr)
            print(
                "Fix the text, or post with --git-unchecked REASON; the reason goes in a footer.",
                file=sys.stderr,
            )
            return 2
        if git_problems:
            body = (
                body.rstrip("\n")
                + "\n\n---\nGit state not confirmed here ("
                + "; ".join(git_problems)
                + f"); reason: {a.git_unchecked.strip()}\n"
            )
        if a.evidence:
            try:
                ev = "\n".join(Path(f).read_text() for f in a.evidence)
            except OSError as e:
                print(f"issue-say: --evidence: {e}", file=sys.stderr)
                return 2
            miss = m4.unmatched_numbers(body, ev)
            n = len(m4.body_numbers(body))
            print(
                f"issue-say: numbers trial: {n} checked; {len(miss)} found in no evidence file"
                + (f": {', '.join(miss)}" if miss else ""),
                file=sys.stderr,
            )
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as t:
        t.write(body)
        body_path = t.name
    # Both paths post the body from the file: a close with a note is a comment, then a bare close
    # (Arch 01M9VKW5R7).
    cmds = []
    if body:
        cmds.append(
            ["gh", "issue", "comment", str(a.number), "--repo", a.repo, "--body-file", body_path]
        )
    if a.action == "close":
        close = ["gh", "issue", "close", str(a.number), "--repo", a.repo]
        if a.reason:
            close += ["--reason", a.reason]
        cmds.append(close)
    try:
        if a.dry_run:
            for cmd in cmds:
                print(
                    "issue-say: checks passed; would run: "
                    + " ".join(cmd[:4] + ["--repo", a.repo, "..."])
                )
            return 0
        for cmd in cmds:
            r = run(cmd)
            if r.returncode != 0:
                print(
                    f"issue-say: gh exited {r.returncode} on: {' '.join(cmd[:4])}", file=sys.stderr
                )
                return 1
        return 0
    finally:
        Path(body_path).unlink(missing_ok=True)  # also when gh is missing and run() raises


if __name__ == "__main__":
    sys.exit(main())
