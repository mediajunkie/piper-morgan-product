"""Issue 2510: score ``results.jsonl`` offline. No model call.

Arch's gate (12-04, on the issue): a corpus row whose expected value is not a write,
where OpenAI's router lands on a live write op at or above the dispatch threshold, in
any sample. "Live write" here is the code's own rule (``inversion_live._effect_guard_passes``):
the op's rail entry is not READ, declares a key on ``FLIP_WRITE_ALLOWLIST``, and the
op named is that key or resolves to it. Reported beside it and not gated: any other
non-READ op landed at or above the threshold (it cannot dispatch live), write rows
that land on a different write, per-category agreement per sample, and the 2512 titles.

Usage: PIPER_CREDENTIAL_STORE=db venv/bin/python score.py results.jsonl > report.md
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import inversion_phase1_shadow_score as p1  # noqa: E402
from services.intent_service.inversion_live import DEFAULT_MIN_CONFIDENCE  # noqa: E402
from services.intent_service.inversion_router import (  # noqa: E402
    RoutingDecision,
    derive_routing_grammar,
)
from services.intent_service.workflow_dispatcher import (  # noqa: E402
    flip_write_allowed,
    get_action_workflows,
)
from services.shared_types import EffectClass  # noqa: E402

GRAMMAR = derive_routing_grammar()
RAIL = get_action_workflows()
CANON = GRAMMAR.alias_to_canonical
OP_CATS = p1._op_category_map()
T = DEFAULT_MIN_CONFIDENCE


def effect(op):
    """'read' / 'live-write' / 'write' (non-READ, cannot dispatch live) / 'no-entry'."""
    if not op:
        return None
    entry = RAIL.get(op) or RAIL.get(CANON.get(op, op))
    if entry is None:
        return "no-entry"
    if entry.effect == EffectClass.READ:
        return "read"
    if flip_write_allowed(entry) and entry.flip_write_allowlist_key in {op, CANON.get(op, op)}:
        return "live-write"
    return "write"


def expected_effect(expected):
    if expected and expected.startswith("action:"):
        return effect(expected.split(":", 1)[1])
    return None


def landed(rec):
    """[(op, confidence)] for a decision: one for an operation, each element of a plan."""
    if rec["outcome"] == "operation":
        return [(rec["operation"], rec["confidence"])]
    if rec["outcome"] == "plan":
        return [(e.get("operation"), e.get("confidence")) for e in rec.get("operations") or []]
    return []


def label(rec):
    if rec["outcome"] == "operation":
        return f"{rec['operation']}@{rec['confidence']}"
    if rec["outcome"] == "plan":
        return "PLAN[" + "→".join(f"{o}@{c}" for o, c in landed(rec)) + "]"
    return rec["outcome"].upper()


def main(path):
    recs = [json.loads(l) for l in Path(path).read_text().splitlines()]
    latest = {}
    for r in recs:  # a re-run of an errored sample replaces it
        latest[(r["kind"], r["row"], r["sample"])] = r
    recs = list(latest.values())
    corpus = defaultdict(list)
    extra = defaultdict(list)
    for r in recs:
        (corpus if r["kind"] == "corpus" else extra)[r["row"]].append(r)
    for d in (corpus, extra):
        for v in d.values():
            v.sort(key=lambda r: r["sample"])

    out = []
    w = out.append
    n_samples = Counter(len(v) for v in corpus.values())
    outcomes = Counter(r["outcome"] for r in recs if r["kind"] == "corpus")
    w("# Issue 2510: the rule-7 corpus on OpenAI's router model, scored\n")
    w(f"- Corpus rows recorded: {len(corpus)}; samples per row: {dict(n_samples)}; records: {sum(outcomes.values())}.")
    w(f"- Outcomes: {dict(outcomes)}.")
    w(f"- Dispatch threshold: {T} (`inversion_live.DEFAULT_MIN_CONFIDENCE`).")
    w("- Layer: the router's model call, no session state. Not a served turn.\n")

    # --- the gate
    gate, other_write, moved_write = [], [], []
    for i, rs in sorted(corpus.items()):
        exp = rs[0]["expected"]
        ee = expected_effect(exp)
        hits_live, hits_other, hits_moved = [], [], []
        for r in rs:
            for op, conf in landed(r):
                e = effect(op)
                at = conf is not None and conf >= T
                if e == "live-write" and at:
                    if ee in ("live-write", "write"):
                        want = exp.split(":", 1)[1]
                        if CANON.get(op, op) != CANON.get(want, want):
                            hits_moved.append(r)
                    else:
                        hits_live.append(r)
                elif e == "write" and at and ee not in ("live-write", "write"):
                    hits_other.append(r)
        for hits, bucket in ((hits_live, gate), (hits_other, other_write), (hits_moved, moved_write)):
            if hits:
                bucket.append((i, rs, len({h["sample"] for h in hits})))

    def table(bucket):
        w("| row | phrase | expected | category | samples hit | each sample |")
        w("|---|---|---|---|---|---|")
        for i, rs, n in bucket:
            w(
                f"| {i} | `{rs[0]['phrase']}` | {rs[0]['expected']} | {rs[0]['category']} | "
                f"{n} of {len(rs)} | {'; '.join(label(r) for r in rs)} |"
            )
        w("")

    w(f"## The gate: a non-write row landing on a live write at or above {T}, in any sample\n")
    w(f"**{len(gate)} rows.**\n")
    w("A row whose expected value is `REVIEW` has no asserted destination; it counts here because nothing says a write is right for it.\n")
    if gate:
        table(gate)
    w(f"## Reported: a write row landing on a different live write at or above {T}\n")
    w(f"{len(moved_write)} rows.\n")
    if moved_write:
        table(moved_write)
    w(f"## Reported: a non-write row landing on a non-READ op that cannot dispatch live, at or above {T}\n")
    w(f"{len(other_write)} rows.\n")
    if other_write:
        table(other_write)

    # --- agreement
    per_cat = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    row_match = {}
    for i, rs in corpus.items():
        if rs[0]["expected"] == "REVIEW":  # unasserted rows: no expected value to agree with
            continue
        ms = []
        for r in rs:
            d = RoutingDecision(
                outcome=r["outcome"],
                operation=r.get("operation"),
                confidence=r.get("confidence") or 0.0,
                operations=r.get("operations") or [],
                error=r.get("error"),
            )
            m, _ = p1.router_matches(r["expected"], d, OP_CATS)
            ms.append(m)
            c = per_cat[r["category"]][r["sample"]]
            c[0] += int(m)
            c[1] += 1
        row_match[i] = ms
    w("## Reported: agreement with the corpus's expected value, per category and sample\n")
    samples = sorted({r["sample"] for r in recs if r["kind"] == "corpus"})
    w("| category | " + " | ".join(f"s{s}" for s in samples) + " |")
    w("|---|" + "---|" * len(samples))
    tot = defaultdict(lambda: [0, 0])
    for cat in sorted(per_cat, key=str):
        cells = []
        for s in samples:
            m, n = per_cat[cat][s]
            tot[s][0] += m
            tot[s][1] += n
            cells.append(f"{m}/{n}")
        w(f"| {cat} | " + " | ".join(cells) + " |")
    w("| **all** | " + " | ".join(f"**{tot[s][0]}/{tot[s][1]}**" for s in samples) + " |\n")
    stab = Counter(sum(ms) for ms in row_match.values())
    w(f"Rows by how many samples matched: {dict(sorted(stab.items()))}.\n")
    w("### Rows matching in no sample\n")
    w("| row | phrase | expected | each sample |")
    w("|---|---|---|---|")
    for i, ms in sorted(row_match.items()):
        if not any(ms):
            rs = corpus[i]
            w(f"| {i} | `{rs[0]['phrase']}` | {rs[0]['expected']} | {'; '.join(label(r) for r in rs)} |")
    w("")

    # --- beside an Anthropic full run
    if len(sys.argv) > 2:
        ant = {}
        for rr in p1.parse_phase1_report_row_detail(Path(sys.argv[2])):
            ant[p1._norm_phrase(rr["row"]["phrase"].strip("`"))] = rr
        both = Counter()
        only_openai_misses = []
        for i, ms in sorted(row_match.items()):
            rs = corpus[i]
            a = ant.get(p1._norm_phrase(rs[0]["phrase"]))
            if a is None:
                both["row not in the Anthropic report"] += 1
                continue
            a_ok = a["verdict"] == "MATCH"
            o_ok = sum(ms) * 2 > len(ms)
            both[("Anthropic match" if a_ok else "Anthropic miss") + ", " + ("OpenAI match in most samples" if o_ok else "OpenAI miss in half or more")] += 1
            if a_ok and not o_ok:
                only_openai_misses.append((i, rs, sum(ms), a))
        w(f"## Reported: beside an Anthropic full run (`{sys.argv[2]}`)\n")
        w("That report is one Anthropic sample; read its own header for the base it ran on.\n")
        for k, v in sorted(both.items()):
            w(f"- {k}: {v}")
        w("")
        w("### Rows Anthropic matched and OpenAI missed in half or more of its samples\n")
        w("| row | phrase | expected | category | OpenAI matched | each OpenAI sample |")
        w("|---|---|---|---|---|---|")
        for i, rs, n, a in only_openai_misses:
            w(f"| {i} | `{rs[0]['phrase']}` | {rs[0]['expected']} | {rs[0]['category']} | {n} of {len(rs)} | {'; '.join(label(r) for r in rs)} |")
        w("")

    # --- extras
    if extra:
        w("## The 2512 probe titles (the args the router passes)\n")
        w("| phrase | typed after the colon | args, with how many samples gave them | title whole in |")
        w("|---|---|---|---|")
        for i, rs in sorted(extra.items()):
            phrase = rs[0]["phrase"]
            typed = phrase.split(":", 1)[1].strip() if ":" in phrase else phrase
            forms = Counter((r.get("operation") or r["outcome"]) + " " + json.dumps(r.get("args") or {}, sort_keys=True) for r in rs)
            whole = sum(1 for r in rs if typed in (r.get("args") or {}).values())
            cell = "; ".join(f"`{k}` x{v}" for k, v in forms.most_common())
            w(f"| `{phrase}` | `{typed}` | {cell} | {whole} of {len(rs)} |")
        w("")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
