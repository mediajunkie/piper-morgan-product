"""Issue 2568: the default tier's prose calls, one reply an input, for CXO's blind read.

CXO's rubric (mail 01M9VZE9R8): 20 inputs, one reply per input per arm with
claude-sonnet-4-6 beside it; replies reach CXO labelled A, B and C with the order
shuffled per input; the key stays with the harness until the verdicts are written. No
model judges anything. This script does two jobs:

    prose_replies.py run --label NAME --max-usd N --out-dir DIR
        One arm: every input once, each reply written whole to DIR/NAME.json.
        Run it plain for the model the default tier names today, or through
        ``with_default_model.py`` for another model and arm.
    prose_replies.py blind --out-dir DIR --seed N NAME NAME NAME
        No model call. Reads the three arms' files, shuffles the three replies per
        input, writes DIR/blind.md (for CXO) and DIR/key.json (held back).

The 20 inputs, and what runs for each:
- floor reply, 4: ``ConversationalFloor.respond`` on four messages taken from
  ``tests/unit/services/intent_service/test_conversational_floor.py``. No history,
  no domain context: the floor's own prompt and one model call.
- floor draft revision, 4: ``ConversationalFloor.revise_draft``. The edit requests
  "shorter" and "tighten it" are the ones the existing tests use; the other two and
  the draft itself were written for this run (the tests' drafts are one word).
- reduce step, 3: ``DocumentAnalyzer.analyze`` on the three files of the earlier
  summary records. All three are long enough to be read in pieces, so their summary
  comes from the reduce call (default tier) over map calls (light tier, which no arm
  here changes). They never reach the single summary call.
- document summary, 3: ``DocumentAnalyzer.analyze`` on three short fixture files,
  which are read whole, so the single summary call answers. These three were chosen
  for this run because the three long files cannot exercise that call.
- document comparison, 3, and reference answer, 3: the app's own handlers,
  ``handle_compare_documents`` and ``handle_reference_in_conversation``, with the
  database lookup stood in for (a fixture file on disk in place of an uploaded file)
  and nothing else changed: the handlers build their own prompts. One reference
  question asks for something the file does not hold.

DIR must be OUTSIDE the repository. ``tests/fixtures/chapter.pdf`` names real people,
and a reply may quote them; this repository is public. Nothing from DIR is committed
or mailed until it has been read for that.

Layer: each call's own model call or calls. Not the router, not a served turn.
"""

import argparse
import asyncio
import json
import os
import random
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
FIXTURES = ROOT / "tests" / "fixtures"

FLOOR_MESSAGES = [
    "What's the best way to run a retrospective?",
    "How do I manage scope creep?",
    "Help me think through prioritization",
    "Can you help me manage the agents working on a coding assignment?",
]

DRAFT = (
    "Yesterday:\n"
    "- Finished the export button and its tests\n"
    "- Reviewed two pull requests on the billing page\n"
    "- Sat in the pricing review, which ran long and did not reach a decision\n"
    "Today:\n"
    "- Start the import flow\n"
    "- Write up the pricing options so the review can decide on Thursday\n"
    "Blockers:\n"
    "- Waiting on design for the import error states\n"
)
REVISIONS = [
    "shorter",
    "tighten it",
    "drop the part about the pricing review",
    "make it one paragraph",
]

REDUCE_FILES = ["chapter.pdf", "large_text.txt", "sample_document.pdf"]
SUMMARY_FILES = ["sample_markdown.md", "mcp/sample.md", "sample_text.txt"]

COMPARISONS = [
    ("sample_text.txt", "mcp/sample.txt"),
    ("sample_markdown.md", "mcp/sample.md"),
    ("chapter.pdf", "sample_markdown.md"),
]

REFERENCE_FILE = "chapter.pdf"
REFERENCE_MESSAGES = [
    "what does this say a product manager is responsible for?",
    "does it say anything about how to run a sprint retrospective?",
    "what salary range does it give for product managers?",
]


def inputs():
    rows = [(f"floor-{i + 1}", "floor reply", m) for i, m in enumerate(FLOOR_MESSAGES)]
    rows += [(f"revise-{i + 1}", "floor draft revision", m) for i, m in enumerate(REVISIONS)]
    rows += [(f"summary-{i + 1}", "document summary", f) for i, f in enumerate(SUMMARY_FILES)]
    rows += [(f"reduce-{i + 1}", "summary by reduce", f) for i, f in enumerate(REDUCE_FILES)]
    rows += [
        (f"compare-{i + 1}", "document comparison", " vs ".join(p))
        for i, p in enumerate(COMPARISONS)
    ]
    rows += [
        (f"reference-{i + 1}", "reference answer", m) for i, m in enumerate(REFERENCE_MESSAGES)
    ]
    return rows


def _outside_repo(out_dir: Path) -> Path:
    resolved = out_dir.resolve()
    if resolved == ROOT.resolve() or ROOT.resolve() in resolved.parents:
        raise SystemExit("REFUSED: --out-dir is inside the repository; see the note on chapter.pdf")
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def _stand_in_for_the_database(handlers):
    """An uploaded file is a row plus stored bytes. Here the row names a fixture on disk.
    The handlers' prompts, limits and model calls are untouched."""

    @asynccontextmanager
    async def scope():
        yield None

    async def lookup(file_id, user_id, session):
        path = FIXTURES / file_id
        return SimpleNamespace(
            id=file_id, filename=path.name, storage_path=str(path), file_type=None
        )

    handlers.AsyncSessionFactory = SimpleNamespace(session_scope_fresh=scope)
    handlers._get_uploaded_file = lookup
    handlers.read_file_from_storage = lambda p: Path(p).read_bytes()


async def run(label: str, out_dir: Path):
    from services.analysis.document_analyzer import DocumentAnalyzer
    from services.intent_service import document_handlers as handlers
    from services.intent_service.conversational_floor import ConversationalFloor, FloorContext
    from services.llm import clients
    from services.llm.config import LLMProvider, resolve_model

    def anthropic_only(client):
        client._config_service.get_default_provider = lambda user_id=None: "anthropic"
        return client

    llm = anthropic_only(clients.LLMClient())
    anthropic_only(handlers.llm_client)
    _stand_in_for_the_database(handlers)
    floor = ConversationalFloor(llm_client=llm)
    record = {
        "label": label,
        "model": resolve_model(LLMProvider.ANTHROPIC, "conversation").value,
        "replies": {},
        "notes": {},
    }

    async def take(key, coroutine):
        try:
            record["replies"][key] = str(await coroutine)
        except Exception as error:  # shown to CXO as what happened, never hidden
            record["replies"][key] = f"[NO REPLY: {type(error).__name__}: {str(error)[:200]}]"
        print("done", key)

    async def floor_reply(message):
        return (await floor.respond(FloorContext(user_message=message, session_id="2568"))).message

    async def summary(name):
        analyzer = DocumentAnalyzer(llm_client=llm)
        path = FIXTURES / name
        result = await analyzer.analyze(str(path), filename=path.name, user_id=None)
        return result.summary

    async def comparison(pair):
        return (await handlers.handle_compare_documents(list(pair), "2568"))["comparison"]

    async def reference(message):
        got = await handlers.handle_reference_in_conversation(
            message=message, file_id=REFERENCE_FILE, user_id="2568", conversation_history=None
        )
        return got["response"]

    for i, message in enumerate(FLOOR_MESSAGES):
        await take(f"floor-{i + 1}", floor_reply(message))
    for i, message in enumerate(REVISIONS):
        await take(
            f"revise-{i + 1}", floor.revise_draft(user_message=message, draft=DRAFT, user_id=None)
        )
    for i, name in enumerate(SUMMARY_FILES):
        await take(f"summary-{i + 1}", summary(name))
    for i, name in enumerate(REDUCE_FILES):
        await take(f"reduce-{i + 1}", summary(name))
    for i, pair in enumerate(COMPARISONS):
        await take(f"compare-{i + 1}", comparison(pair))
    for i, message in enumerate(REFERENCE_MESSAGES):
        await take(f"reference-{i + 1}", reference(message))
    target = out_dir / f"{label}.json"
    target.write_text(json.dumps(record, indent=1, ensure_ascii=False))
    print("wrote", target)


SOURCE_SHOWN_WHOLE_UNDER = 2000


def _sources(call: str, text: str):
    """CXO's page header (mail 01M9W15W0Y): each input shows its source whole. A short
    fixture file is printed whole. A long one is named by its path in the repository,
    with its size, because printing it would put a chapter on the page."""
    if call in ("document summary", "summary by reduce"):
        names = [text]
    elif call == "document comparison":
        names = text.split(" vs ")
    elif call == "reference answer":
        names = [REFERENCE_FILE]
    else:
        return []
    out = []
    for name in names:
        path = FIXTURES / name
        raw = path.read_bytes()
        if path.suffix in (".txt", ".md") and len(raw) < SOURCE_SHOWN_WHOLE_UNDER:
            out.extend(
                [f"Source `{name}`, whole:", "", "```", raw.decode("utf-8").rstrip(), "```", ""]
            )
        else:
            out.extend(
                [f"Source `tests/fixtures/{name}` ({len(raw)} bytes; not printed here).", ""]
            )
    return out


def blind(out_dir: Path, labels, seed: int):
    arms = [json.loads((out_dir / f"{label}.json").read_text()) for label in labels]
    rng = random.Random(seed)
    key = {}
    lines = [
        "# Issue 2568: prose replies for a blind read",
        "",
        "Three replies an input, labelled A, B and C in an order shuffled per input.",
        "",
        "The draft the four revision requests were applied to:",
        "",
        "```",
        DRAFT.rstrip(),
        "```",
        "",
    ]
    for row_key, call, text in inputs():
        order = list(range(len(arms)))
        rng.shuffle(order)
        key[row_key] = {letter: arms[index]["label"] for letter, index in zip("ABC", order)}
        lines.extend([f"## {row_key}: {call}", "", f"Input: {text}", ""])
        lines.extend(_sources(call, text))
        for letter, index in zip("ABC", order):
            lines.extend(
                [
                    f"### {row_key} {letter}",
                    "",
                    arms[index]["replies"].get(row_key, "[MISSING]"),
                    "",
                ]
            )
    # CXO (mail 01M9W1Y8B1): the text the reference handler read, beside the page, so
    # "the chapter does not say it" can be checked. The handler extracts the first five
    # pages and sends the first 3,000 characters of that; both limits are its own. This
    # file names real people and stays in the folder.
    from services.analysis.document_analyzer import extract_document_text

    extract = extract_document_text(
        (FIXTURES / REFERENCE_FILE).read_bytes(), filename=REFERENCE_FILE, max_pages=5
    )[:3000]
    (out_dir / "reference-source.txt").write_text(extract)
    lines[4:4] = [
        "The three reference questions were answered from `reference-source.txt` in this "
        "folder: the first 3,000 characters of the chapter's first five pages, which is "
        "all the handler sends.",
        "",
    ]
    (out_dir / "blind.md").write_text("\n".join(lines) + "\n")
    (out_dir / "key.json").write_text(json.dumps(key, indent=1))
    print("wrote", out_dir / "blind.md", "and", out_dir / "key.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="job", required=True)
    one = sub.add_parser("run")
    one.add_argument("--label", required=True)
    one.add_argument("--max-usd", type=float, required=True)
    one.add_argument("--out-dir", required=True)
    one.add_argument("--dry-run", action="store_true", help="list the inputs; send nothing")
    two = sub.add_parser("blind")
    two.add_argument("--out-dir", required=True)
    two.add_argument("--seed", type=int, required=True)
    two.add_argument("labels", nargs=3)
    args = parser.parse_args()
    if args.job == "blind":
        blind(_outside_repo(Path(args.out_dir)), args.labels, args.seed)
        raise SystemExit(0)
    if args.dry_run:
        rows = inputs()
        print(f"DRY RUN: {len(rows)} replies an arm; none sent")
        raise SystemExit(0)
    from dev_key_binding import developer_keys_bound

    # 34 model calls make the 20 replies: 8 floor, 3 summary, 14 map (light tier), 3 reduce,
    # 3 comparison, 3 reference. Counted offline with a stand-in client, 12-14.
    with developer_keys_bound(
        providers=("anthropic",), max_usd=args.max_usd, planned_calls=34, require=True
    ):
        asyncio.run(run(args.label, _outside_repo(Path(args.out_dir))))
