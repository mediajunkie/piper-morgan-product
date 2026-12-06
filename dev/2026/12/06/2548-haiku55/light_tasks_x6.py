"""Issue 2548: the three op-local light-tier tasks, their own rows, x6 (Arch, 01M962KS5M).

Calls each resolver's own function (``resolve_todo_selection``, ``resolve_document_mode``,
``resolve_milestone``) directly, with the app's client and the provider forced to
Anthropic, SAMPLES times a row, and prints each row's outcomes. Run it plain for the
model the light tier names today, or through ``with_light_model.py`` for another model.
Layer: the resolver's one model call. Not the router, not a served turn.

Rows:
- todo_selection: the twelve corpus rows that expect ``list_todos_query`` plus
  "what's my next todo?".
- document_mode: the five corpus rows that expect ``analyze_document`` plus three
  named-file asks (a fact in a .txt, a "what does X say about Y" in a .txt, a whole-file
  ask).
- milestone_resolution: the eight phrasings and the milestone fixture of
  ``scripts/probe_milestone_resolver.py``.

    light_tasks_x6.py --max-usd 0.25 --out OUT.md   (env-stripped, PIPER_CREDENTIAL_STORE=db)
"""

import argparse
import asyncio
import collections
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SAMPLES = int(os.environ.get("SAMPLES", "6"))
EXTRA_TODO = ["what's my next todo?"]
EXTRA_DOC = [
    "how many bags did section 2 collect in harbor-report.txt?",
    "what does harbor-report.txt say about pricing tiers?",
    "analyze harbor-report.txt",
]


def _rows():
    import yaml

    corpus = yaml.safe_load((ROOT / "tests/fixtures/inversion_corpus_phase0.yaml").read_text())[
        "corpus"
    ]
    todo = [r["phrase"] for r in corpus if r["expected"] == "action:list_todos_query"]
    doc = [r["phrase"] for r in corpus if r["expected"] == "action:analyze_document"]
    spec = importlib.util.spec_from_file_location(
        "probe", ROOT / "scripts" / "probe_milestone_resolver.py"
    )
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    return (
        todo + [p for p in EXTRA_TODO if p not in todo],
        doc + [p for p in EXTRA_DOC if p not in doc],
        probe.PHRASES,
        probe.MILESTONES,
    )


async def run(out: Path):
    from services.intent_service.document_mode_resolve import resolve_document_mode
    from services.intent_service.milestone_resolve import resolve_milestone
    from services.intent_service.todo_select_resolve import resolve_todo_selection
    from services.llm.clients import LLMClient
    from services.llm.config import LLMProvider, resolve_model

    llm = LLMClient()
    llm._config_service.get_default_provider = lambda user_id=None: "anthropic"
    todo, doc, mile, milestones = _rows()
    model = resolve_model(LLMProvider.ANTHROPIC, "document_map").value
    lines = [
        f"# Issue 2548: light-tier tasks x{SAMPLES} on `{model}` (Anthropic)",
        "",
        f"Rows: todo_selection {len(todo)}, document_mode {len(doc)}, "
        f"milestone_resolution {len(mile)}. Layer: each resolver's one model call.",
        "",
    ]

    async def table(title, phrases, call, label):
        lines.extend([f"## {title}", "", "| phrase | outcomes |", "|---|---|"])
        for phrase in phrases:
            seen = collections.Counter()
            for _ in range(SAMPLES):
                seen[label(await call(phrase))] += 1
            cell = ", ".join(f"{k} x{v}" for k, v in sorted(seen.items()))
            lines.append(f"| {phrase} | {cell} |")
        lines.append("")

    await table(
        "todo_selection",
        todo,
        lambda p: resolve_todo_selection(p, llm_service=llm, user_id=None),
        lambda r: r.outcome,
    )
    await table(
        "document_mode",
        doc,
        lambda p: resolve_document_mode(p, llm_service=llm, user_id=None),
        lambda r: r.outcome,
    )

    def mile_label(r):
        if r.outcome == "picked":
            return f"picked:{milestones[r.index]['title']}"
        return r.outcome

    await table(
        "milestone_resolution",
        mile,
        lambda p: resolve_milestone(p, milestones, llm_service=llm, user_id=None),
        mile_label,
    )
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    from dev_key_binding import developer_keys_bound

    parser = argparse.ArgumentParser()
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    todo, doc, mile, _ = _rows()
    with developer_keys_bound(
        providers=("anthropic",),
        max_usd=args.max_usd,
        planned_calls=(len(todo) + len(doc) + len(mile)) * SAMPLES,
        require=True,
    ):
        asyncio.run(run(Path(args.out)))
