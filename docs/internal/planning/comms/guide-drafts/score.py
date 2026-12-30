"""Rough Flesch-Kincaid grade for a guide draft. A guide, not a gate.
Strips the header, [check] marks, ledger, tables and markdown before counting."""

import re
import sys


def syllables(w):
    w = w.lower().strip(".,!?;:'\"()")
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and n > 1 and not w.endswith("le"):
        n -= 1
    return max(n, 1)


for path in sys.argv[1:]:
    t = open(path, encoding="utf-8").read()
    t = t.split("\n## Check ledger")[0]
    lines = [l for l in t.splitlines() if l and not l.startswith(("#", ">", "|", "<!--"))]
    t = " ".join(lines)
    t = re.sub(r"\[check [0-9.]+\]", "", t)
    t = re.sub(r"[*_`]", "", t)
    sents = [s for s in re.split(r"[.!?]+(?:\s|$)", t) if re.search(r"[A-Za-z]", s)]
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", t)
    if not sents or not words:
        print(path, "no text")
        continue
    syl = sum(syllables(w) for w in words)
    grade = 0.39 * len(words) / len(sents) + 11.8 * syl / len(words) - 15.59
    print(
        f"{path}: grade {grade:.1f}, {len(words)} words, {len(sents)} sentences, {len(words)/len(sents):.1f} words per sentence"
    )
