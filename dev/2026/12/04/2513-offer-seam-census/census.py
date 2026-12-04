"""Issue 2513 item 1: census for widening the unarmed-offer seam's family (Arch's
condition, mail 01M90TS8ZA: every new match must be a true offer before it lands; the
bar 2311's widening passed).

Scans the repository's served transcripts, control runs and reports under ``dev/`` for
sentences that end in a question mark, using the seam's own sentence splitter, and
compares today's detector with a candidate. Prints the count of files and questions,
and every question the candidate matches that today's detector does not.

Candidate (two shapes, both seen on 2026-12-04):
  A. a lead of any length that ends in a COMMA, then an opener
     ("Since you wanted ..., would you like me to ...?");
  B. a lead of one to three words with NO punctuation, then an opener
     ("Still want me to ...?").

Usage: census.py   (from the repository root; reads only)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service import unarmed_offer as uo

OPENERS = "|".join(uo._OFFER_OPENERS)
CAND_A = re.compile(
    r"^(?P<lead>.+?),\s+(?:" + OPENERS + r")\s+(?P<predicate>\S.*?)\s*\?$",
    re.IGNORECASE | re.DOTALL,
)
CAND_B = re.compile(
    r"^(?P<lead>[\w'’]+(?:\s+[\w'’]+){0,2})\s+(?:" + OPENERS + r")\s+(?P<predicate>\S.*?)\s*\?$",
    re.IGNORECASE | re.DOTALL,
)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read", re.IGNORECASE)


def questions(text: str):
    for start, end in uo._split_sentences(text):
        s = text[start:end].strip().lstrip(uo._LEADING_DECORATION).strip()
        s = s.rstrip(uo._CLOSING_QUOTES).strip()
        if s.endswith("?") and len(s) < 600:
            yield " ".join(s.split())


files = [
    p
    for p in sorted(Path("dev").rglob("*"))
    if p.is_file() and p.suffix in (".txt", ".md", ".csv") and NAME.search(p.name)
    and "2513-offer-seam-census" not in str(p)
]
seen = set()
total = 0
new_a, new_b, new_b_open = {}, {}, {}
for path in files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    text = text.replace("\\n", "\n")
    for q in questions(text):
        total += 1
        if q in seen:
            continue
        seen.add(q)
        if uo._OFFER_SENTENCE_RE.match(q):
            continue
        body = q[len("PIPER:") :].strip() if q.startswith("PIPER:") else q
        if uo._OFFER_SENTENCE_RE.match(body):
            continue
        if CAND_A.match(body):
            new_a.setdefault(body, str(path))
        elif CAND_B.match(body):
            # B, refined: a lead that opens an open question ("Which one should I
            # delete?", "What would you like me to post?") is not an offer. The word
            # set is the module's own ``_QUESTION_STARTS``; no new list.
            if uo._is_open_question(body):
                new_b_open.setdefault(body, str(path))
            else:
                new_b.setdefault(body, str(path))
print(f"files scanned: {len(files)}; questions: {total}; distinct: {len(seen)}")
print(f"already matched by today's detector (distinct): {sum(1 for q in seen if uo._OFFER_SENTENCE_RE.match(q))}")
for label, found in (
    ("A, comma lead of any length", new_a),
    ("B, short lead with no punctuation, not an open question", new_b),
    ("B's exclusions: the lead opens an open question (kept OUT of the family)", new_b_open),
):
    print(f"\n## new matches, shape {label}: {len(found)}")
    for q, where in found.items():
        print(f"- {q}\n    [{where}]")
