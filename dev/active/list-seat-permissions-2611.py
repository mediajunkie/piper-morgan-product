#!/usr/bin/env python3
"""List the seats' tool permissions for issue 2611, row 1 (CIO, 2026-12-11).

xian runs this by hand: a seat's own read of these files was refused by
auto mode (2611 comment 7639609116). It reads 13 settings files and prints
only their `permissions` keys (allow, ask, deny, defaultMode,
additionalDirectories). No other settings key and no value outside
`permissions` is printed. Anything credential-shaped inside a rule is masked
to its first and last four characters.

Usage:  python3 -I dev/active/list-seat-permissions-2611.py
        (--root DIR replaces the home directory, for a test on fixture files)
"""

import json
import os
import re
import sys

SEATS = ["arch", "cio", "comms", "cxo", "docs", "exec", "host", "lead", "pa", "ppm", "web"]
KEYS = ["defaultMode", "allow", "ask", "deny", "additionalDirectories"]

# Credential shapes, masked wherever they appear in a rule.
PATTERNS = [
    re.compile(r"(?i)\b(sk-ant-[A-Za-z0-9_\-]{8,})"),
    re.compile(r"\b(sk-[A-Za-z0-9_\-]{16,})"),
    re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{16,})"),
    re.compile(r"\b(github_pat_[A-Za-z0-9_]{16,})"),
    re.compile(r"\b(xox[abprs]-[A-Za-z0-9\-]{10,})"),
    re.compile(r"(FlyV1 [A-Za-z0-9_\-+/=,]{16,})"),
    re.compile(r"\b(fo1_[A-Za-z0-9_\-]{16,})"),
    re.compile(r"(?i)((?:key|token|secret|password|passwd|pwd|auth)[A-Za-z0-9_]*=[^\s\"')]{4,})"),
    re.compile(r"(?i)(bearer\s+[A-Za-z0-9._\-]{8,})"),
    re.compile(r"://([^/\s:@]+:[^/\s@]+)@"),  # user:password in a URL
    re.compile(r"\b([A-Za-z0-9_\-+/]{32,}={0,2})"),  # any long opaque string
]


def mask_one(s):
    return s[:4] + "…" + s[-4:] if len(s) > 8 else "…"


def mask(text):
    for pat in PATTERNS:
        text = pat.sub(lambda m: m.group(0).replace(m.group(1), mask_one(m.group(1))), text)
    return text


def files(home):
    out = [
        ("shared user layer", os.path.join(home, ".claude-pm/settings.json")),
        (
            "repo project layer",
            os.path.join(home, "Development/piper-morgan-product/.claude/settings.json"),
        ),
    ]
    for s in SEATS:
        out.append(
            (
                f"seat {s} local layer",
                os.path.join(
                    home, f"Development/piper-morgan-worktrees/{s}/.claude/settings.local.json"
                ),
            )
        )
    return out


def main():
    home = os.path.expanduser("~")
    if len(sys.argv) == 3 and sys.argv[1] == "--root":
        home = sys.argv[2]
    elif len(sys.argv) != 1:
        print(__doc__.split("Usage:")[1].strip())
        return 2
    listed = files(home)
    read = 0
    for label, path in listed:
        shown = path.replace(home, "~", 1)
        print(f"== {label}: {shown}")
        try:
            with open(path) as fh:
                data = json.load(fh)
        except FileNotFoundError:
            print("   (file absent)")
            continue
        except (OSError, ValueError) as e:
            print(f"   (not read: {type(e).__name__})")
            continue
        read += 1
        perms = data.get("permissions") if isinstance(data, dict) else None
        if not isinstance(perms, dict):
            print("   (no permissions key)")
            continue
        for k in KEYS:
            if k not in perms:
                continue
            v = perms[k]
            if isinstance(v, list):
                print(f"   {k} ({len(v)}):")
                for rule in v:
                    print(f"     {mask(str(rule))}")
            else:
                print(f"   {k}: {mask(str(v))}")
        other = sorted(set(perms) - set(KEYS))
        if other:
            print(f"   other permissions keys present, values not printed: {', '.join(other)}")
    print(f"{read} files read of {len(listed)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
