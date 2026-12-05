"""Issue 2525 (Arch, 12-05): what every recorded create_todo landing stores, by the
handler's own chain, in whichever source tree this runs from (cwd). No model call.
Run once on main and once on the candidate branch, then diff the two outputs.

Usage: (cd <tree>; PIPER_CREDENTIAL_STORE=db python targets_measure.py results.jsonl results-anthropic-x1.jsonl)
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from services.domain.models import Intent  # noqa: E402
from services.intent_service.todo_handlers import TodoIntentHandlers  # noqa: E402
from services.shared_types import IntentCategory  # noqa: E402

handler = TodoIntentHandlers.__new__(TodoIntentHandlers)
rows = Counter()
for path in sys.argv[1:]:
    provider = "anthropic" if "anthropic" in Path(path).name else "openai"
    for line in Path(path).read_text().splitlines():
        r = json.loads(line)
        if r.get("operation") != "create_todo":
            continue
        args = r.get("args") or {}
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action="create_todo",
            confidence=1.0,
            context={"inversion_args": args, "original_message": r["phrase"]},
        )
        titles = handler.resolve_create_titles(intent, r["phrase"])
        rows[(provider, r["phrase"], json.dumps(args, sort_keys=True), json.dumps(titles))] += 1
for (provider, phrase, args, titles), n in sorted(rows.items()):
    print(f"{provider} | {phrase} | {args} | {titles} | x{n}")
