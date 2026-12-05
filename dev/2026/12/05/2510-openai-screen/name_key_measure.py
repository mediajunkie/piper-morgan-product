"""Issue 2525 (Arch's ruling 2 on 2510, 12-05): what a create-todo turn stores on OpenAI
today, beside what it would store with ``name`` read as a title key. No model call.

For every recorded ``create_todo`` landing in ``results.jsonl`` the handler's own chain
(``TodoIntentHandlers.resolve_create_titles``) runs twice on the recorded args and the
phrase: once as main has it, once with ``name`` appended to ``ROUTER_TODO_TEXT_KEYS``.
Also prints the key census: for each non-READ op the router landed on, every set of arg
keys it returned, with counts.

Usage: PIPER_CREDENTIAL_STORE=db venv/bin/python name_key_measure.py results.jsonl
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))

import score  # noqa: E402
from services.domain.models import Intent  # noqa: E402
from services.intent_service.todo_handlers import TodoIntentHandlers  # noqa: E402
from services.shared_types import IntentCategory  # noqa: E402


def titles(handler, args, phrase):
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=1.0,
        context={"inversion_args": args, "original_message": phrase},
    )
    return handler.resolve_create_titles(intent, phrase)


def main(path):
    recs = [json.loads(l) for l in Path(path).read_text().splitlines()]
    handler = TodoIntentHandlers.__new__(TodoIntentHandlers)
    main_keys = TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS
    rows = defaultdict(Counter)
    for r in recs:
        if r.get("operation") != "create_todo":
            continue
        args = r.get("args") or {}
        TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS = main_keys
        today = titles(handler, args, r["phrase"])
        TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS = main_keys + ("name",)
        try:
            with_name = titles(handler, args, r["phrase"])
        finally:
            TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS = main_keys
        rows[(r["kind"], r["row"], r["phrase"])][
            (json.dumps(args, sort_keys=True), json.dumps(today), json.dumps(with_name))
        ] += 1
    print("# create_todo on OpenAI: stored today beside stored with `name` read\n")
    print(f"title keys on main: {main_keys}; second column adds `name` after them.\n")
    print("| phrase | router args | stored today | stored with `name` | samples | same |")
    print("|---|---|---|---|---|---|")
    n = same = 0
    for (kind, row, phrase), forms in sorted(rows.items()):
        for (args, today, with_name), c in forms.most_common():
            n += c
            eq = today == with_name
            same += c if eq else 0
            print(f"| `{phrase}` | `{args}` | `{today}` | `{with_name}` | {c} | {'same' if eq else '**differs**'} |")
    print(f"\n{n} create_todo landings; {same} store the same title either way; {n - same} differ.\n")

    print("# Key census: arg keys OpenAI returned, per non-READ op\n")
    census = defaultdict(Counter)
    for r in recs:
        for e in [r] if r["outcome"] == "operation" else (r.get("operations") or []) if r["outcome"] == "plan" else []:
            op = e.get("operation")
            if score.effect(op) in ("live-write", "write"):
                census[(score.effect(op), op)][tuple(sorted((e.get("args") or {}).keys()))] += 1
    print("| op | effect | key sets returned (count) |")
    print("|---|---|---|")
    for (eff, op), c in sorted(census.items()):
        print(f"| {op} | {eff} | " + "; ".join(f"`{list(k)}` x{v}" for k, v in c.most_common()) + " |")


if __name__ == "__main__":
    main(sys.argv[1])
