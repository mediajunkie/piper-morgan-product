#!/usr/bin/env python3
# Concept: docs/internal/operations/hooks-registry.md (the guard-pm-checkout row); CLAUDE.md hard rule 1.
# Logic for guard-pm-checkout.sh (kept in its own file: embedding Python in a shell string broke on
# quotes, and a crashed hook exits 2, which would block EVERY git call; caught in testing 2026-10-04).
# 2026-12-29 (CIO, memory-only rules review section 3): one rule here applies in EVERY worktree, not
# only PM's: `git stash -u` / `--include-untracked` / `-a` / `--all` without `-m <tag>`. The stash
# stack is shared across worktrees and -u removes untracked files from disk, so an untagged entry can
# be popped by another session and the files are gone from yours (memory
# stash_u_captures_untracked_files_and_removes_from_disk).
import json
import os
import re
import shlex
import sys

try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)  # unparseable input: not ours to judge (fail open)
cmd = (d.get("tool_input") or {}).get("command") or ""
cwd = d.get("cwd") or os.getcwd()
pm = os.path.realpath(os.environ["PM_CHECKOUT"])


def real(p, base):
    p = os.path.expanduser(p.strip("\"'"))
    return os.path.realpath(p if os.path.isabs(p) else os.path.join(base, p))


def is_pm(p):
    return p == pm or p.startswith(pm + os.sep)


target_base = cwd
bad = []
bad_any = []  # refused in any worktree
for seg in re.split(r"&&|\|\||;|\n|\|", cmd):
    try:
        toks = shlex.split(seg, posix=True)
    except ValueError:
        toks = seg.split()
    if not toks:
        continue
    if toks[0] == "cd" and len(toks) > 1:
        target_base = real(toks[1], target_base)
        continue
    if "git" not in toks:
        continue
    i = toks.index("git")
    rest = toks[i + 1 :]
    tgt = target_base
    while rest and rest[0].startswith("-"):  # global options before the subcommand
        if rest[0] == "-C" and len(rest) > 1:
            tgt = real(rest[1], tgt)
            rest = rest[2:]
            continue
        if rest[0] == "-c" and len(rest) > 1:
            rest = rest[2:]
            continue
        rest = rest[1:]
    if rest and rest[0] == "stash":
        sargs = rest[1:]
        if sargs and sargs[0] == "push":
            sargs = sargs[1:]
        if not sargs or sargs[0].startswith("-"):  # a bare `git stash [opts]` means `push`
            short = [a[1:] for a in sargs if re.fullmatch(r"-[a-zA-Z]+", a)]
            untracked = any(a in ("--include-untracked", "--all") for a in sargs) or any(
                set(c) & {"u", "a"} for c in short
            )
            tagged = (
                any(a == "--message" or a.startswith("--message=") for a in sargs)
                or any("m" in c for c in short)
                or any(a.startswith("-m") and len(a) > 2 for a in sargs)
            )
            if untracked and not tagged:
                bad_any.append(seg.strip())
                continue
    if not rest or not is_pm(tgt):
        continue
    sub, args = rest[0], rest[1:]
    why = None
    if sub == "checkout" and ("--" in args or "." in args):
        why = "checkout overwrites working-tree files"
    elif sub == "restore" and "--staged" not in args and "-S" not in args:
        why = "restore (without --staged) overwrites working-tree files"
    elif sub == "reset" and "--hard" in args:
        why = "reset --hard discards working-tree changes"
    elif sub == "clean" and any(a.startswith("-") and ("f" in a or "x" in a) for a in args):
        why = "clean deletes untracked files"
    elif sub == "stash" and not (args and args[0] in ("list", "show")):
        why = "stash removes working-tree changes (and the stack is shared)"
    if why:
        bad.append((seg.strip(), why))
for s in bad_any:
    print(
        f"BLOCKED by guard-pm-checkout (stash rule, any worktree): `{s}` stashes untracked files with no "
        "-m tag. The stash stack is shared by every worktree, and -u removes those files from disk, so "
        "another session can pop your entry. Use `git stash push -u -m <unique-tag>`, take the entry's "
        "SHA from `git stash list --format='%H %gs'`, and restore with `git stash apply <sha>`. "
        "Better still, set work aside in a WIP commit.",
        file=sys.stderr,
    )
if bad_any and not bad:
    sys.exit(2)
if bad:
    for s, why in bad:
        print(
            f"BLOCKED by guard-pm-checkout (R6 step 1): `{s}` targets PM's main checkout ({pm}): {why}.",
            file=sys.stderr,
        )
    print(
        "PM edits there without committing; discarded changes are unrecoverable (CLAUDE.md HARD RULE).",
        file=sys.stderr,
    )
    print(
        "Do the work from your own worktree instead. If PM explicitly asked for this, PM runs it.",
        file=sys.stderr,
    )
    sys.exit(2)
sys.exit(0)
