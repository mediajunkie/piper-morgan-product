"""Issue 2729, served 2026-12-20 on beta 5d92eb1766 (Web 01MA9XA5G114HWPBCJV34XQCS1):
after a delete pick released on its second unresolved answer, the general reply wrote
'To confirm — you want to delete both "call mom" todos (the two overdue ones)?' with
nothing armed, and the "never mind" that answered it got the nothing-is-running line.

Candidate D: a second-person statement of the person's wish, asked as a question
("you want to X?", "you'd like to X?", "you want me to X?"), bare or after a short lead
("To confirm —", "Just to confirm,", "So"). Counts every served question the candidate
would newly match, for Arch to rule on (the bar every earlier widening passed: each new
match is an unarmed offer). Same file set and splitter as 2513's census.

Usage: census_you_want_to.py   (from the repository root; reads only)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service import unarmed_offer as uo

# A first form let any one-to-four-word lead run straight into "you" with no separator.
# It matched 64 sentences, nearly all the seam's own rewrite ("If you'd like me to X,
# just tell me directly — or Y?") and open questions with "do you want to" inside. This
# form requires the sentence to START with the wish: bare, after "so", or after a short
# lead that ENDS in a dash, comma or colon. A lead that begins with "if" is a condition,
# not a confirm, and stays out.
CAND_D = re.compile(
    r"^(?:(?!if\b)(?P<lead>[\w'’]+(?:\s+[\w'’]+){0,3})\s*[—–:,]\s+|(?P<so>(?:so|and\s+so)[,]?\s+))?"
    r"you(?:\s+(?:still|really|just))?"
    r"(?:\s+want|['’]d\s+like|\s+would\s+like)\s+(?:me\s+)?to"
    r"\s+(?P<predicate>\S.*?)\s*\?$",
    re.IGNORECASE | re.DOTALL,
)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read", re.IGNORECASE)
SERVED_TODAY = [
    'To confirm — you want to delete both "call mom" todos (the two overdue ones)?',
    "Can you tell me which one (first or second in the list)?",
    "If you want to clear one, tell me which?",  # near-miss shape, written here, not served
    "I can do that if you want to delete both?",  # mid-sentence, written here
    "So you want to clear the first one?",  # written here
]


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
    and "offer-seam-census" not in str(p)
]
seen, total, new_d, new_d_open = set(), 0, {}, {}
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
        if CAND_D.match(body):
            (new_d_open if uo._is_open_question(body) else new_d).setdefault(body, str(path))
print(f"files scanned: {len(files)}; questions: {total}; distinct: {len(seen)}")
for label, found in (
    ("D, 'you want to' / 'you'd like to', not an open question", new_d),
    ("D's exclusions: opens an open question", new_d_open),
):
    print(f"\n## new matches, shape {label}: {len(found)}")
    for q, where in found.items():
        print(f"- {q}\n    [{where}]")
print(
    "\n## the sentences of 2026-12-20 (first two served; the rest written here as near-misses and a control)"
)
for s in SERVED_TODAY:
    print(
        f"- {s}\n    seam today: {bool(uo._OFFER_SENTENCE_RE.match(s))}; "
        f"candidate D: {bool(CAND_D.match(s))}; open question: {uo._is_open_question(s)}"
    )
