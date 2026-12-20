"""Issue 2737: a question that is a bare destructive command ("Delete the first "call
mom" (overdue, due 2026-12-19)?", "To confirm — delete the first "web temp dup"
todo?"), written by the chat model with nothing armed. The offer seam passes it.

Census over the same file set as 2729's and 2732's: QUESTION sentences that open with
a destructive verb, optionally led by "to confirm", "so", "and", "ok", "just to
confirm". Each distinct match is split by what follows it in the file: "(yes/no)"
straight after is the mark of code's own armed confirm; anything else is listed with
one file and the text before it, to be read for whether anything was armed.

Usage: census_bare_destructive_question.py   (from the repository root; reads only)
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service import unarmed_offer as uo

VERBS = r"delete|remove|clear|complete|archive|cancel|erase|mark|close|wipe|drop"
FAMILY = re.compile(
    r"^(?:(?:just\s+)?to\s+confirm\s*[—–:,-]*\s*)?(?:(?:so|and|ok|okay|alright),?\s+)?"
    rf"(?P<verb>{VERBS})\b.*\?$",
    re.IGNORECASE | re.DOTALL,
)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read", re.IGNORECASE)

files = [
    p
    for p in sorted(Path("dev").rglob("*"))
    if p.is_file()
    and p.suffix in (".txt", ".md", ".csv")
    and NAME.search(p.name)
    and "-census" not in str(p)
]
questions = 0
armed_form, other = {}, {}
for path in files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").replace("\\n", "\n")
    except OSError:
        continue
    for start, end in uo._split_sentences(text):
        raw = text[start:end].strip().lstrip(uo._LEADING_DECORATION).strip()
        s = " ".join(raw.rstrip(uo._CLOSING_QUOTES).strip().split())
        if not s or len(s) > 600 or not s.endswith("?"):
            continue
        questions += 1
        body = s[len("PIPER:") :].strip() if s.startswith("PIPER:") else s
        m = FAMILY.match(body)
        if not m:
            continue
        after = text[end : end + 40]
        bucket = armed_form if re.match(r"[\s\"'”’*_`]*\(yes/no\)", after) else other
        entry = bucket.setdefault(
            body,
            {"n": 0, "files": [], "before": " ".join(text[max(0, start - 260) : start].split()),
             "verb": m.group("verb").lower(), "seam": None},
        )
        entry["n"] += 1
        if str(path) not in entry["files"]:
            entry["files"].append(str(path))

for bucket in (armed_form, other):
    for body, e in bucket.items():
        e["seam"] = uo.enforce_armed_offers(body)[1]

print(f"files scanned: {len(files)}; question sentences: {questions}")
for label, found in (
    ('FOLLOWED BY "(yes/no)": the form of code\'s own confirm', armed_form),
    ('NOT followed by "(yes/no)": to be read', other),
):
    verbs = {}
    for e in found.values():
        verbs[e["verb"]] = verbs.get(e["verb"], 0) + 1
    print(
        f"\n== {label}: {len(found)} distinct, {sum(e['n'] for e in found.values())} occurrences; "
        f"by verb {dict(sorted(verbs.items()))}; "
        f"the seam as built rewrites {sum(1 for e in found.values() if e['seam'])} of the distinct"
    )
    if found is armed_form:
        for body, e in sorted(found.items())[:12]:
            print(f"  [{e['n']}x] {body[:150]}")
        if len(found) > 12:
            print(f"  … and {len(found) - 12} more distinct")
        continue
    for body, e in sorted(found.items()):
        print(f"\n  [{e['n']}x in {len(e['files'])} file(s); seam rewrites: {e['seam']}] {body[:300]}")
        print(f"     first file: {e['files'][0]}")
        print(f"     before: …{e['before'][-220:]}")
