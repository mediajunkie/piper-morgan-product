#!/usr/bin/env python3
# Concept: docs/internal/operations/hooks-registry.md (the guard-browser-launch row).
# Logic for guard-browser-launch.sh. Any error exits 0 (fail open); only a judged launch exits 2.
import json
import re
import shlex
import sys

FLAG = "--use-mock-keychain"
# A token that IS a Chrome or Chromium program (not a folder that merely contains one).
BROWSER = re.compile(
    r"(?:^|/)(?:Contents/MacOS/(?:Google Chrome(?: for Testing| Canary| Beta| Dev)?|Chromium)"
    r"|chrome|chromium|chromium-browser|google-chrome(?:-stable)?|chrome-headless-shell)$"
)
APP = re.compile(r"chrom(e|ium)", re.IGNORECASE)
# Inside a quoted script a program sits among punctuation (`system("<b>`), and an app path
# holds spaces, so neither is a whole token (issue 2950). WORD cuts script punctuation;
# APP_PATH finds the app's program path anywhere in a token.
WORD = re.compile(r"[^\s\"'`(){};|&<>\\]+")
APP_PATH = re.compile(
    r"Contents/MacOS/(?:Google Chrome(?: for Testing| Canary| Beta| Dev)?|Chromium)"
    r"(?=[\s\"'`\\);]|$)"
)


def program_end(tok):
    """Where the first browser program in `tok` ends, or None if it names none."""
    ends = [m.end() for m in WORD.finditer(tok) if BROWSER.search(m.group())]
    ends += [m.end() for m in APP_PATH.finditer(tok)]
    starts = [m.start() for m in WORD.finditer(tok) if BROWSER.search(m.group())]
    starts += [m.start() for m in APP_PATH.finditer(tok)]
    if not starts:
        return None
    return ends[starts.index(min(starts))]


# `$(`, `(`, `)` and backticks are separators too, so a program inside them is read (Arch).
SPLIT = re.compile(r"&&|\|\||;|\n|\||\$\(|\(|\)|`|(?<![>&\d])&(?![>&])")
TELL = re.compile(r"tell\s+application\s+\\?[\"'][^\"']*chrom", re.IGNORECASE)
WRAPPERS = {"nohup", "exec", "command", "time", "caffeinate", "setsid", "nice"}
# Commands that may NAME a browser program without starting it. Any other command with a
# browser program among its words is refused (HOST, 2026-11-17: `timeout 5 <program>`,
# `arch -arm64 <program>`, `sudo -u <user> <program>` and `xargs <program>` passed a list of
# known wrappers; an unknown wrapper must fail closed).
# Commands that cannot run their arguments (HOST 01MB9V4Q4M). Only for these is the quote-aware
# split kept; every other segment is also cut by SPLIT, as before, so `awk '...system(...)'` or
# `node -e '...'` naming the browser inside quotes is still refused.
PURE_READERS = {
    "grep",
    "egrep",
    "rg",
    "echo",
    "printf",
    "cat",
    "ls",
    "head",
    "tail",
    "wc",
    "sort",
    "uniq",
    "diff",
    "strings",
    "file",
    "stat",
    "which",
    "type",
}

NOT_LAUNCHERS = {
    "ls",
    "strings",
    "file",
    "stat",
    "grep",
    "egrep",
    "rg",
    "codesign",
    "echo",
    "printf",
    "cat",
    "test",
    "[",
    "[[",
    "lsof",
    "ps",
    "pgrep",
    "pkill",
    "kill",
    "md5",
    "shasum",
    "xattr",
    "which",
    "type",
    "mdls",
    "otool",
    "plutil",
    "du",
    "wc",
    "head",
    "tail",
    "sed",
    "awk",
    "git",
    "gh",
    "brew",
    "npm",
    "npx",
    "pip",
    "pip3",
    "python",
    "python3",
    "node",
    "cd",
    "export",
    "chmod",
    "cp",
    "mv",
    "rm",
    "mkdir",
    "touch",
    "diff",
    "sort",
    "uniq",
    "tee",
    "true",
    "false",
    "dirname",
    "basename",
    "realpath",
    "readlink",
}
SHELLS = {"bash", "sh", "zsh", "/bin/bash", "/bin/sh", "/bin/zsh"}
ASSIGN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.DOTALL)
VAR = re.compile(r"^\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?$")


HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
FEEDS_SHELL = re.compile(r"(?:^|[\s;&|(/])(?:bash|sh|zsh|osascript)(?:\s|$)")


def without_heredoc_text(cmd):
    """The command with heredoc bodies taken out: text going to a file is not a launch
    (PA, 2026-11-17: a log entry quoting a browser command was refused). A heredoc fed
    to a shell (``bash <<EOF``) is kept, because its body does run."""
    out, end, keep = [], None, False
    for line in cmd.split("\n"):
        if end is not None:
            if line.strip() == end:
                end = None
            elif keep:
                out.append(line)
            continue
        out.append(line)
        m = HEREDOC.search(line)
        if m:
            end, keep = m.group(2), bool(FEEDS_SHELL.search(line[: m.start()]))
    return "\n".join(out)


INTO_SHELL = re.compile(r"\|\s*(?:sudo\s+)?(?:\S*/)?(?:bash|sh|zsh)(?:\s|$)")


def segments(cmd):
    """Split a command into simple commands on shell operators, outside quotes (Arch 01MB9T9M4K).

    SPLIT alone cut inside quotes, so `grep -E "a|<browser>|b"` made a segment whose first word was
    the browser, and a read was refused. Here a stack of contexts is kept: top level, a single
    quote, a double quote, `$(`, `(` and a backtick. Inside single quotes nothing splits. Inside
    double quotes only `$(` and a backtick split, and open a new context. Inside `$(`, `(` and a
    backtick the text is parsed as at top level (operators split, quotes nest), and the closer
    pops back to where it was opened, so `echo "$(grep x; <browser>)"` still splits at the `;`
    (Arch 01MB9V0D8B). A backslash outside single quotes escapes the next character. Splitting
    more than the shell does can only refuse more, never less, so on any doubt this errs toward
    a split.
    """
    out, buf, stack, i = [], [], [None], 0
    n = len(cmd)

    def cut():
        out.append("".join(buf))
        buf.clear()

    while i < n:
        c, top = cmd[i], stack[-1]
        if top == "'":
            buf.append(c)
            if c == "'":
                stack.pop()
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            buf.append(cmd[i : i + 2])
            i += 2
            continue
        if cmd.startswith("$(", i):
            cut()
            stack.append("$(")
            i += 2
            continue
        if c == "`":
            cut()
            if top == "`":
                stack.pop()
            else:
                stack.append("`")
            i += 1
            continue
        if top == '"':
            buf.append(c)
            if c == '"':
                stack.pop()
            i += 1
            continue
        # Top level, or inside $( ), ( ) or backticks: parsed alike.
        if c in "'\"":
            stack.append(c)
            buf.append(c)
            i += 1
            continue
        if c == "(":
            cut()
            stack.append("(")
            i += 1
            continue
        if c == ")":
            cut()
            if top in ("$(", "("):
                stack.pop()
            i += 1
            continue
        m = SPLIT.match(cmd, i)
        if m and m.end() > i:
            cut()
            i = m.end()
            continue
        buf.append(c)
        i += 1
    cut()
    return out


def launches(cmd, names=None, depth=0, strict=False):
    """Reasons this command is refused (empty when it is fine)."""
    names = set() if names is None else names  # variables holding a browser path
    bad = []
    cmd = without_heredoc_text(cmd)
    # Text piped into a shell runs, so no command in it keeps the reader excuse (Arch):
    # `echo <program> | sh`.
    strict = strict or bool(INTO_SHELL.search(cmd))
    if TELL.search(cmd):
        bad.append("tell application")
    pieces = []
    for seg in segments(cmd):
        try:
            first = shlex.split(seg.strip().lstrip("({ !"), posix=True)[:1]
        except ValueError:
            first = []
        if first and first[0].rsplit("/", 1)[-1] in PURE_READERS:
            pieces.append(seg)
        else:
            pieces.extend(SPLIT.split(seg))
    for seg in pieces:
        seg = seg.strip().lstrip("({ ").rstrip(")} ")
        try:
            toks = shlex.split(seg, posix=True)
        except ValueError:
            toks = seg.split()
        while toks:  # leading NAME=value words, then wrappers such as nohup or env
            m = ASSIGN.match(toks[0])
            if m:
                if BROWSER.search(m.group(2)):
                    names.add(m.group(1))
                toks = toks[1:]
            elif toks[0] in WRAPPERS:
                toks = toks[1:]
            elif toks[0] == "env":
                toks = toks[1:]
                while toks and toks[0].startswith("-"):
                    toks = toks[2:] if toks[0] == "-u" else toks[1:]
            else:
                break
        if not toks:
            continue
        word, args = toks[0], toks[1:]

        def is_program(tok):
            var = VAR.match(tok)
            # A quoted string may hold the program and its arguments ("<b> --y"); BROWSER is
            # anchored at the end, so find it inside the token too (issues 2949, 2950).
            return (
                bool(BROWSER.search(tok))
                or program_end(tok) is not None
                or bool(var and var.group(1) in names)
            )

        if word in SHELLS and "-c" in args and depth < 3:
            i = args.index("-c")
            if i + 1 < len(args):
                bad.extend(launches(args[i + 1], names, depth + 1))
            continue
        if word in ("open", "/usr/bin/open", "osascript", "/usr/bin/osascript"):
            # `open -a` can pass the flag after --args; osascript can't pass it at all.
            if any(APP.search(a) for a in args) and (
                word.endswith("osascript") or FLAG not in args
            ):
                bad.append(word)
            continue

        def flagged(tok):
            """The flag where the program sees it (Arch 01MB9XRSQS): as its own argument, or as
            a word after the program inside this same quoted token. Never inside another
            argument: the shell hands "note --use-mock-keychain" to the browser as one value."""
            if FLAG in args:
                return True
            end = program_end(tok)
            return end is not None and FLAG in tok[end:].split()

        if is_program(word):
            if not flagged(word):
                bad.append(word)
            continue
        if not strict and word.rsplit("/", 1)[-1] in NOT_LAUNCHERS:
            continue
        if depth < 3:  # `eval "<program> --x"`: a quoted argument that is itself a command
            for a in args:
                if " " in a.strip() and not is_program(a):
                    bad.extend(launches(a, names, depth + 1, strict))
        named = [a for a in args if is_program(a)]
        named = [a for a in named if not flagged(a)]
        if named:
            bad.append(f"{word} ... {named[0]}")
    return bad


def main():
    try:
        d = json.load(sys.stdin)
        cmd = (d.get("tool_input") or {}).get("command") or ""
        bad = launches(cmd)
    except Exception:
        return 0
    if not bad:
        return 0
    print(
        "guard-browser-launch: REFUSED. This command starts a Chrome or Chromium browser without "
        f"{FLAG}, so it could read or write xian's login keychain (his rule of 2026-11-11; "
        "2026-11-17: 'ensure it doesn't recur'). Use the browser tool, or the seat browser "
        "(scripts/seat_browser.py; Pard's LaunchAgent starts it). If you must start one by hand, "
        f"put {FLAG} among its arguments. If the command only reads the program file and was "
        "refused anyway, tell CIO; do not work around this refusal.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
