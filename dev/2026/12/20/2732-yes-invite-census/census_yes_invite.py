"""Issue 2732: after the seam rewrites an unarmed confirm, a statement that invites a
yes can survive beside it ("Say yes and I'll send that through.", served 2026-11-06).

Arch's census (mail 01MAA0MX5C4BSPTAH811ETMYKW): over the same file set as 2729's,
count STATEMENT sentences of an anchored yes-invite family: sentence-initial "say yes",
"just say yes", "reply yes", "say the word" or "just say the word", optionally led by
"and" or "so", ending in "." or "!". For each distinct match this prints one file and
the text just before it, so the turn can be read for whether anything was armed.

Usage: census_yes_invite.py   (from the repository root; reads only)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service import unarmed_offer as uo

YES_INVITE = re.compile(
    r"^(?:(?:and|so),?\s+)?(?:just\s+)?(?:say\s+yes|reply\s+yes|say\s+the\s+word)\b.*[.!]$",
    re.IGNORECASE | re.DOTALL,
)
# Looser, for the near-miss list only: any sentence that holds one of the phrases.
ANYWHERE = re.compile(r"\b(?:say\s+yes|reply\s+yes|say\s+the\s+word)\b", re.IGNORECASE)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read", re.IGNORECASE)

files = [
    p
    for p in sorted(Path("dev").rglob("*"))
    if p.is_file()
    and p.suffix in (".txt", ".md", ".csv")
    and NAME.search(p.name)
    and "offer-seam-census" not in str(p)
    and "yes-invite-census" not in str(p)
]
sentences = 0
family, elsewhere = {}, {}
for path in files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").replace("\\n", "\n")
    except OSError:
        continue
    for start, end in uo._split_sentences(text):
        raw = text[start:end].strip().lstrip(uo._LEADING_DECORATION).strip()
        s = " ".join(raw.rstrip(uo._CLOSING_QUOTES).strip().split())
        if not s or len(s) > 600:
            continue
        sentences += 1
        body = s[len("PIPER:") :].strip() if s.startswith("PIPER:") else s
        if not ANYWHERE.search(body):
            continue
        before = " ".join(text[max(0, start - 260) : start].split())
        bucket = family if YES_INVITE.match(body) else elsewhere
        entry = bucket.setdefault(body, {"n": 0, "files": [], "before": before})
        entry["n"] += 1
        if str(path) not in entry["files"]:
            entry["files"].append(str(path))

print(f"files scanned: {len(files)}; sentences: {sentences}")
for label, found in (
    ("FAMILY: sentence-initial yes-invite statement", family),
    ("NOT IN FAMILY: the phrase elsewhere in a sentence (near-misses)", elsewhere),
):
    print(f"\n== {label}: {len(found)} distinct, {sum(e['n'] for e in found.values())} occurrences")
    for body, e in sorted(found.items()):
        print(f"\n  [{e['n']}x in {len(e['files'])} file(s)] {body}")
        print(f"     first file: {e['files'][0]}")
        print(f"     before: …{e['before'][-220:]}")
