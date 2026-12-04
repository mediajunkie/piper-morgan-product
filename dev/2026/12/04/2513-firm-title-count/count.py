"""Issue 2513 finding 2 (Arch 01M917RSZC): before building the stricter firm-binding
rule, count the rows that would newly get the one-item confirm.

The rule: a completion binds firmly only when the person's own message contains the
whole stored title (case and whitespace normalised), or the target is an ordinal or a
range on a shown list, or the turn answers a confirm. A title the router supplies that
the message does not contain is loose.

What can be counted from files: the corpus rows whose expected operation is
``complete_todo`` and whose expected args carry a ``name:`` target. The corpus does not
hold the stored titles, so the name the router is expected to pass stands in for the
title: a row is "contained" when the phrase contains that name, "not contained" when
it does not. Today a not-contained name still completes at once whenever it equals a
stored title exactly (the ``mark the room done`` case); under the rule it confirms.

Usage: count.py   (from the repository root; reads only)
"""

import sys
from pathlib import Path

import yaml


def norm(s: str) -> str:
    return " ".join(str(s).casefold().replace("’", "'").split())


def rows(node):
    if isinstance(node, dict):
        if "phrase" in node:
            yield node
        for v in node.values():
            yield from rows(v)
    elif isinstance(node, list):
        for v in node:
            yield from rows(v)


total = named = contained = 0
not_contained = []
for path in sorted(Path("tests/fixtures").glob("inversion_corpus*.yaml")):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    for row in rows(data):
        expected = str(row.get("expected", ""))
        if expected != "action:complete_todo":
            continue
        total += 1
        args = row.get("expected_args") or {}
        names = [t[5:] for t in (args.get("targets") or []) if str(t).lower().startswith("name:")]
        if not names:
            continue
        named += 1
        phrase = norm(row["phrase"])
        missing = [n for n in names if norm(n).strip("\"'") not in phrase]
        if missing:
            not_contained.append((path.name, row["phrase"], names))
        else:
            contained += 1
print(f"corpus rows expecting complete_todo: {total}")
print(f"  with at least one name: target: {named}")
print(f"  every name contained in the phrase (firm under the rule, if it is a whole title): {contained}")
print(f"  a name the phrase does not contain (would newly confirm): {len(not_contained)}")
for f, phrase, names in not_contained:
    print(f"    - [{f}] {phrase!r} -> {names}")
