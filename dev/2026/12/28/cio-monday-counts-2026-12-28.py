"""CIO Monday counts, 12-28: numbers trial week three and mail overrides/acks since 12-21 10:17 (copied from the 12-21 script; window and file names changed, plus a priced-evidence read).
Reads v4 mail through mail4's own functions. Run from the repo root: python3 <this file>."""

import collections
import json
import re
import subprocess
import sys

sys.path.insert(0, "scripts")
import mail4

SINCE = "2026-12-21T10:17"
tip = mail4.fetch_tip()
msgs = [
    m
    for m in mail4.all_messages(tip)
    if str(m.get("sent_at", "")) >= SINCE and m.get("type") != "canary"
]
print(f"mails since {SINCE} (canaries excluded): {len(msgs)}")
# --- numbers trial: sends carrying evidence
ev = [m for m in msgs if isinstance(m.get("evidence"), dict)]
by = collections.Counter(m["from"] for m in ev)
checked = sum(int(m["evidence"].get("numbers") or 0) for m in ev)
unm = [(m["from"], m["id"], u) for m in ev for u in (m["evidence"].get("unmatched") or [])]
with_unm = sum(1 for m in ev if m["evidence"].get("unmatched"))
print(
    f"evidence sends: {len(ev)} by {dict(by)}; numbers checked {checked}; unmatched {len(unm)}; sends with >=1 unmatched {with_unm}"
)
for f, i, u in unm:
    print(f"  unmatched {f} {i} {u!r}")
# --- send overrides and cite overrides in bodies
so = [m for m in msgs if "\n---\nSent with unread mail (" in (m.get("_body") or "")]
co = [m for m in msgs if "\n---\nCites mail not read here (" in (m.get("_body") or "")]
print(f"send overrides: {len(so)} {dict(collections.Counter(m['from'] for m in so))}")
print(f"cite overrides: {len(co)} {dict(collections.Counter(m['from'] for m in co))}")


# --- classify unmatched by rule (week one's classes plus the 12-14 carry-forward's new ones)
def cls(u, body):
    if re.fullmatch(r"\d{10,11}", u):
        return "comment or run id (10-11 digits)"
    if u in ("4.6", "5.5", "4.5", "5.0", "4.8"):
        return "model version"
    if re.fullmatch(r"\d{4}", u) and 1000 <= int(u) <= 2800:
        return 'issue number (no "issue" word)'
    if re.search(r"\$" + re.escape(u) + r"\b", body):
        return "dollar amount"
    if re.fullmatch(r"0\.\d+", u):
        return "decimal under 1"
    if "." in u:
        return "decimal 1 or more"
    return "other integer"


bodies = {m["id"]: (m.get("_body") or "") for m in ev}
c = collections.Counter(cls(u, bodies[i]) for f, i, u in unm)
print("unmatched by class:", c.most_common())
days = collections.Counter(str(m["sent_at"])[:10] for m in ev)
print("evidence sends by day:", sorted(days.items()))
# --- claims count: corrections by subject (12-14 vocabulary, unchanged)
VOC = r"correct|retract|wrong|slip|overstat|withdraw|refused|not on origin|mistak|erratum|misread|amend|miscount|typo"
hits = [m for m in msgs if re.search(VOC, str(m.get("subject", "")), re.I)]
print(f"correction-vocabulary hits: {len(hits)} of {len(msgs)}")
for m in sorted(hits, key=lambda m: str(m["sent_at"])):
    print(f"  H {str(m['sent_at'])[5:10]} {m['from']:5} {m['id'][:10]} {str(m['subject'])[:110]}")
print("mails by day:", sorted(collections.Counter(str(m["sent_at"])[:10] for m in msgs).items()))
# --- acked unread
au = collections.Counter()
total_ack = 0
for role in ["arch", "cio", "comms", "cxo", "docs", "exec", "host", "lead", "pa", "ppm", "web"]:
    for line in (mail4.show(tip, f"acks/{role}.log") or "").splitlines():
        p = line.split(" ", 3)
        if len(p) >= 3 and p[1] >= SINCE:
            total_ack += 1
            if "acked unread" in line:
                au[role] += 1
print(f"ack lines since {SINCE}: {total_ack}; acked unread: {sum(au.values())} {dict(au)}")
# --- kept corrections (hand-classified by subject, CIO; one reader)
kept = [
    l.split("\t")
    for l in open("dev/2026/12/28/claims-kept-2026-12-28.tsv").read().splitlines()
    if l.strip()
]
byid = {m["id"][:10]: m for m in msgs}
missing = [k[0] for k in kept if k[0] not in byid]
print(f"kept {len(kept)} of {len(hits)} hits; ids not found: {missing}")
print(f"rate {100*len(kept)/len(msgs):.1f} per 100 of {len(msgs)}")
print(
    "by seat:", collections.Counter(byid[k[0]]["from"] for k in kept if k[0] in byid).most_common()
)
print("by seam:", collections.Counter(k[1] for k in kept).most_common())
md = collections.Counter(str(m["sent_at"])[:10] for m in msgs)
kd = collections.Counter(str(byid[k[0]]["sent_at"])[:10] for k in kept if k[0] in byid)
for d in sorted(md):
    print(
        f"  {d}: {kd[d]} / {md[d]}" + (f"  ({100*kd[d]/md[d]:.1f} per 100)" if md[d] > 100 else "")
    )
# --- where the issue-number unmatched sit, and which subjects carry the dollar amounts (added at the 12-21 START)
ctx = collections.Counter()
dol = collections.Counter()
for m in ev:
    b = m.get("_body") or ""
    for u in m["evidence"].get("unmatched") or []:
        if re.fullmatch(r"\d{4}", u) and 1000 <= int(u) <= 2800:
            mm = re.search(r"(.{0,12})\b" + u + r"\b(.{0,3})", b)
            if mm:
                pre = mm.group(1)
                k = (
                    "line start"
                    if re.search(r"(^|\n)\W*$", pre)
                    else (
                        'after "issue"' if re.search(r"issues?\W*$", pre, re.I) else "mid-sentence"
                    )
                )
                ctx[k + (" + colon" if mm.group(2).startswith(":") else "")] += 1
        if re.search(r"\$" + re.escape(u) + r"\b", b):
            s = re.findall(r"\b2\d{3}\b", str(m["subject"]))
            dol[s[0] if s else "no issue in subject"] += 1
print("issue-number contexts:", ctx.most_common())
print("dollar amounts by subject issue:", dol.most_common())
