"""Issue 2513, served 2026-12-04 on beta 1804c804d2 (Web 01M917CSVV): after a delete
confirm was dropped by a list turn, the floor's list ended 'Still want to delete "call
the florist"?' with nothing armed, and the "yes" that answered it got the
nothing-is-waiting line.

Candidate C: the opener "want to" with no "me" (the person's wish, not Piper's offer to
act): "Still want to delete X?", "Do you want to mark it done?", "Want to go ahead?".
Counts every served question the candidate would newly match, for Arch to rule on
(the bar every earlier widening passed: each new match is an unarmed offer).

Usage: census_want_to.py   (from the repository root; reads only)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service import unarmed_offer as uo

CAND_C = re.compile(
    r"^(?:(?P<lead>[\w'’]+(?:\s+[\w'’]+){0,2})\s*[—–:,-]?\s+)?"
    r"(?:do\s+you\s+(?:still\s+)?want\s+to|(?:still\s+)?want\s+to|would\s+you\s+(?:still\s+)?like\s+to)"
    r"\s+(?P<predicate>\S.*?)\s*\?$",
    re.IGNORECASE | re.DOTALL,
)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read", re.IGNORECASE)


def questions(text):
    for start, end in uo._split_sentences(text):
        s = text[start:end].strip().lstrip(uo._LEADING_DECORATION).strip()
        s = s.rstrip(uo._CLOSING_QUOTES).strip()
        if s.endswith("?") and len(s) < 600:
            yield " ".join(s.split())


files = [
    p
    for p in sorted(Path("dev").rglob("*"))
    if p.is_file()
    and p.suffix in (".txt", ".md", ".csv")
    and NAME.search(p.name)
    and "2513-offer-seam-census" not in str(p)
]
seen, total, new_c, new_c_open = set(), 0, {}, {}
for path in files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").replace("\\n", "\n")
    except OSError:
        continue
    for q in questions(text):
        total += 1
        if q in seen:
            continue
        seen.add(q)
        body = q[len("PIPER:") :].strip() if q.startswith("PIPER:") else q
        if uo._OFFER_SENTENCE_RE.match(body):
            continue
        if CAND_C.match(body):
            (new_c_open if uo._is_open_question(body) else new_c).setdefault(body, str(path))
print(f"files scanned: {len(files)}; questions: {total}; distinct: {len(seen)}")
for label, found in (
    ("C, 'want to' with no 'me', not an open question", new_c),
    ("C's exclusions: opens an open question", new_c_open),
):
    print(f"\n## new matches, shape {label}: {len(found)}")
    for q, where in found.items():
        print(f"- {q}\n    [{where}]")
