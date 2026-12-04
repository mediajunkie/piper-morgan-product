"""Issue 2505: score the OpenAI results with the same steps
``scripts/router_batch.py parse-classifier`` uses (JSON extract, the classifier's
verb-to-action step, a registry lookup), and say whether each reply landed on a key
registered to a router-hidden entry. Usage: score_openai.py REQS_DIR RESULTS.jsonl"""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from services.intent_service.action_registry import Verb, verb_sourcetype_to_legacy_action
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows

register_default_workflows()
W = get_action_workflows()
reqs = {}
for name in ("12-neutral", "12-piper_md", "13-neutral", "13-piper_md"):
    for line in (Path(sys.argv[1]) / f"reqs-{name}.jsonl").read_text().splitlines():
        r = json.loads(line)
        reqs[r["custom_id"]] = r["phrase"]
cells = defaultdict(Counter)
models = Counter()
for line in Path(sys.argv[2]).read_text().splitlines():
    d = json.loads(line)
    label = d["custom_id"].rsplit("-", 2)[0]
    models[f"{d.get('provider')}:{d.get('model')}"] += 1
    if d["type"] != "succeeded":
        cells[(label, reqs[d["custom_id"]])]["ERROR"] += 1
        continue
    m = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", d["text"], re.DOTALL)
    try:
        p = json.loads(m.group(0)) if m else None
    except ValueError:
        p = None
    if not isinstance(p, dict) or "action" not in p:
        cells[(label, reqs[d["custom_id"]])]["UNPARSED"] += 1
        continue
    action = str(p["action"])
    st = p.get("source_type")
    st = st.strip() if isinstance(st, str) else None
    if st is not None and st.lower() in ("", "null", "none", "n/a"):
        st = None
    try:
        verb = Verb(str(p.get("verb")).strip().lower()) if p.get("verb") else None
    except ValueError:
        verb = None
    if verb is not None:
        action = verb_sourcetype_to_legacy_action(verb, st) or action
    e = W.get(action)
    kind = "hidden" if e is not None and not e.router_visible else ("visible" if e else "unregistered")
    cells[(label, reqs[d["custom_id"]])][f"{action} [{kind}]"] += 1
print(f"served: {dict(models)}")
print("| base | phrase | landed on a hidden entry's key | outcomes |")
print("|---|---|---|---|")
for (label, phrase), c in cells.items():
    n = sum(c.values())
    hit = sum(v for k, v in c.items() if k.endswith("[hidden]"))
    print(f"| {label} | {phrase} | {hit} of {n} | {', '.join(f'{k} ×{v}' for k, v in c.most_common())} |")
