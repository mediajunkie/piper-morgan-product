#!/usr/bin/env python3
"""Version-words lint: warns when planning prose muddles the public beta and 1.0.

xian, 2026-12-19 (decisions.log): 0.8.x = alpha; 0.9.x = beta (MVP); 0.9.0.x = iteration
on the private beta; 0.9.1 = public beta; 1.0 = first production release. The public beta
comes before 1.0 by definition. The 12-10 scope proposal still asked whether the public
beta fell "inside 1.0, or the first release after it", although the PPM briefing already
pointed at a release model that ordered them correctly. A pointer did not stop it, so this
check reads the prose (CIO's root-cause proposal 01MA8EN9RC; Exec's go 01MA8EQTX2).

It reads the Markdown under docs/internal/planning/, docs/internal/product/ and
docs/briefing/, and docs/VERSION_NUMBERING.md itself, one sentence at a time, and flags:
  - "public beta" in the same sentence as "inside / within / in / part of / after 1.0"
  - a sentence that equates 1.0 with the MVP ("1.0 is the MVP", "MVP = 1.0", "1.0.x =
    reached MVP")
A sentence with a negation ("can't come after 1.0") is not flagged for the first.
Text struck through (~~...~~), quoted ("...", “...”) or in backticks is skipped, so a
correction may show the old wording and a document may quote the muddle as an example.
A line carrying <!-- version-words: ok --> is skipped (a sentence that describes the muddle).

Warn-only, because a phrase match is a heuristic: it prints a GitHub warning for each hit
with xian's five lines, and always exits 0. HOST reviews changes to it (a CI check).

Usage: python scripts/version_words_lint.py [--repo PATH]
Concept: docs/VERSION_NUMBERING.md
"""

import argparse
import re
import sys
from pathlib import Path

ROOTS = ("docs/internal/planning", "docs/internal/product", "docs/briefing")
FILES = ("docs/VERSION_NUMBERING.md",)

MEANINGS = (
    "0.8.x = alpha; 0.9.x = beta (MVP); 0.9.0.x = private-beta iterations; "
    "0.9.1 = public beta; 1.0 = first production release (xian, 2026-12-19). "
    "The public beta ships before 1.0. See docs/VERSION_NUMBERING.md."
)

SKIP_SPANS = re.compile(r"~~.*?~~|\"[^\"\n]*\"|“[^”\n]*”|`[^`\n]*`")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z*(\[_])")
PUBLIC_BETA = re.compile(r"public[\s-]+beta", re.I)
BETA_AROUND_1_0 = re.compile(
    r"\b(?:inside|within|in|part\s+of|after)\s+(?:the\s+)?(?:v)?1\.0\b", re.I
)
NEGATION = re.compile(r"\b(?:not|never|cannot)\b|n't\b", re.I)
OK_MARKER = "<!-- version-words: ok -->"
ONE_IS_MVP = re.compile(
    r"\b(?:v)?1\.0(?:\.0|\.x)?\b\**\s*(?:=|:|→|->|is|means|marks)\s*(?:[\w-]+\s+){0,3}MVP\b"
    r"|\bMVP\s*(?:=|:|is|means|release\s+is)\s*(?:the\s+)?(?:v)?1\.0\b",
    re.I,
)


def hits_in(text: str) -> list[tuple[str, str]]:
    found = []
    for sentence in SENTENCE_END.split(SKIP_SPANS.sub(" ", text)):
        if (
            PUBLIC_BETA.search(sentence)
            and BETA_AROUND_1_0.search(sentence)
            and not NEGATION.search(sentence)
        ):
            found.append(("public beta placed inside or after 1.0", sentence.strip()))
        elif ONE_IS_MVP.search(sentence):
            found.append(("1.0 equated with the MVP", sentence.strip()))
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    args = ap.parse_args()
    repo = Path(args.repo)
    files = sorted(p for root in ROOTS for p in (repo / root).rglob("*.md") if p.is_file())
    files += [repo / f for f in FILES if (repo / f).is_file()]
    hits = []
    for path in files:
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), 1
        ):
            if OK_MARKER in line:
                continue
            for why, sentence in hits_in(line):
                hits.append((path.relative_to(repo).as_posix(), lineno, why, sentence))
    where = ", ".join(ROOTS + FILES)
    print(
        f"version-words lint: {len(files)} Markdown files read under {where}; {len(hits)} flagged"
    )
    for rel, lineno, why, sentence in hits:
        excerpt = sentence if len(sentence) <= 160 else sentence[:157] + "..."
        print(f"::warning file={rel},line={lineno}::{why}: {excerpt} | {MEANINGS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
