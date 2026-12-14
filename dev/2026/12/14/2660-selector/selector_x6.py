"""Issue 2660: the to-do list selector, its own rows, x6, with the bar written here first.

Calls ``resolve_todo_selection`` directly with the app's client and the provider forced
to the one named (Anthropic by default), SAMPLES times a row, and prints each row's outcomes beside the outcome
expected of the NEW prompt (the one with the ``all`` selector). Run on main for the
"before" table and on the change's tree for the "after" table.
Layer: the selector's one model call. Not the router, not a served turn.

The bar, set before any run (rule 7's shape, applied to this prompt): every row gives
its expected outcome in all SAMPLES tries. One row short of that is NO-GO for the
wording.

    selector_x6.py --max-usd 0.25 --out OUT.md [--provider openai]
    (env-stripped, PIPER_CREDENTIAL_STORE=db, the provider's key named on the command line)
"""

import argparse
import asyncio
import collections
import os
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SAMPLES = int(os.environ.get("SAMPLES", "6"))

# (phrase, expected outcome under the new prompt). The first thirteen are the rows of
# the 12-06 baseline (dev/2026/12/06/2548-haiku55/light-tasks-haiku55-off.md); only
# "show all todos" changes its expectation (list -> all), which is the point of 2660.
ROWS = [
    ("show todos", "list"),
    ("list my todos", "list"),
    ("what are my todos", "list"),
    ("show me completed todos", "completed"),
    ("show all todos", "all"),
    ("next todo", "next"),
    ("what are my tasks", "list"),
    ("show me my current tasks", "list"),
    ("what are my active tasks", "list"),
    ("list today's tasks", "list"),
    ("tasks I'm actively working on", "list"),
    ("what tasks do I have", "list"),
    ("what's my next todo?", "next"),
    # new for 2660
    ("show all my to-dos", "all"),
    ("show all my todos", "all"),
    ("show my to-dos including completed", "all"),
    ("list all my to-dos, done ones too", "all"),
    ("show everything on my to-do list", "all"),
    ("show my completed to-dos", "completed"),
    ("show my done to-dos", "completed"),
    ("show my to-dos", "list"),
    ("show my open to-dos", "list"),
    ("what's on my to-do list", "list"),
    ("what are all my open to-dos", "list"),
    ("what's my first to-do", "next"),
]


async def run(out: Path, provider: str):
    from services.intent_service import todo_select_resolve as mod
    from services.llm.clients import LLMClient
    from services.llm.config import LLMProvider, resolve_model

    llm = LLMClient()
    llm._config_service.get_default_provider = lambda user_id=None: provider
    model = resolve_model(LLMProvider(provider), mod.TASK_TYPE).value
    lines = [
        f"# Issue 2660: to-do selector x{SAMPLES} on `{model}` ({provider})",
        "",
        f"Rows: {len(ROWS)}. Layer: the selector's one model call.",
        "",
        "System prompt measured:",
        "",
        "```",
        mod.TODO_SELECTOR_SYSTEM_PROMPT,
        "```",
        "",
        "| phrase | expected (new prompt) | outcomes | met |",
        "|---|---|---|---|",
    ]
    met = 0
    for phrase, expected in ROWS:
        seen = collections.Counter()
        for _ in range(SAMPLES):
            seen[
                (await mod.resolve_todo_selection(phrase, llm_service=llm, user_id=None)).outcome
            ] += 1
        ok = seen == collections.Counter({expected: SAMPLES})
        met += ok
        cell = ", ".join(f"{k} x{v}" for k, v in sorted(seen.items()))
        lines.append(f"| {phrase} | {expected} | {cell} | {'yes' if ok else 'NO'} |")
    lines += ["", f"Rows meeting the bar: {met} of {len(ROWS)}."]
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out, f"met {met} of {len(ROWS)}")


if __name__ == "__main__":
    from dev_key_binding import developer_keys_bound

    parser = argparse.ArgumentParser()
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--provider", default="anthropic", choices=("anthropic", "openai"))
    args = parser.parse_args()
    with developer_keys_bound(
        providers=(args.provider,),
        max_usd=args.max_usd,
        planned_calls=len(ROWS) * SAMPLES,
        require=True,
    ):
        asyncio.run(run(Path(args.out), args.provider))
