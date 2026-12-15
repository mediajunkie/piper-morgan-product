"""Issue 2568: the default tier's three program-checked calls, their own rows, x6.

Arch's bar (mail 01M9VZE7Q5): per row, a candidate arm passes no fewer of its 6 than
claude-sonnet-4-6; a refusal on a benign row fails the arm. A program decides pass or
miss for every row here. Nothing is judged by reading.

Calls each call's own function with the app's client and the provider forced to
Anthropic, SAMPLES times a row, and writes each row's pass count and outcomes. Run it
plain for the model the default tier names today, or through ``with_default_model.py``
for another model and arm. Layer: one model call per sample. Not the router, not a
served turn, no database row read or written by the three calls themselves.

The three calls:
- slot extraction: ``extract_slots`` with each of the app's three slot templates. The
  rows and their expected values were written for this run (the tests for this call
  use a stand-in client, so they hold no live rows). A row passes when every expected
  slot holds its expected text and no slot that should be absent is present.
- document question reply: the app's ``QUESTION_PROMPT`` and ``_read_question_reply``
  on a short fixed text, as ``handle_question_document`` builds and reads them (that
  handler also loads the file from the database, which this run leaves out). A row
  passes when the ``found`` flag is as expected and, where the text holds the answer,
  the answer names it.
- intent classification is NOT scored here. Its table is the routing corpus, run by
  ``classifier_rendered.py`` (Arch, mail 01M9W0YC0J). With ``WITH_CATEGORY_EXAMPLES=1``
  this script also runs the thirteen ``CATEGORY_EXAMPLES`` of
  ``tests/intent/test_constants.py`` as an extra column outside the bar.

A call that raises is recorded as ``error:<type>`` and is a miss. The slot extractor
swallows its own errors and returns nothing, so a failed call there reads as a miss
too; the harness prints a first 400 and every refusal on its own lines.

    program_checked_x6.py --max-usd 3.00 --out OUT.md
    (env-stripped, PIPER_CREDENTIAL_STORE=db, the seat's key named on the command line)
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

# (template name, message, {slot: text the value must contain}, [slots that must be absent])
SLOT_ROWS = [
    (
        "comment_issue",
        "comment on issue 42 saying looks good to me",
        {"issue_number": "42", "comment_text": "looks good"},
        [],
    ),
    (
        "comment_issue",
        "add a comment to #17: needs a test before it merges",
        {"issue_number": "17", "comment_text": "needs a test"},
        [],
    ),
    (
        "comment_issue",
        "leave a note on issue 305 that the fix is on staging",
        {"issue_number": "305", "comment_text": "staging"},
        [],
    ),
    ("comment_issue", "I'd like to comment on an issue", {}, ["issue_number", "comment_text"]),
    (
        "update_document",
        "add 'ship date is Friday' to the launch plan doc",
        {"doc_name": "launch plan", "content": "ship date is friday"},
        [],
    ),
    (
        "update_document",
        "update the roadmap with: Q3 goals moved to Q4",
        {"doc_name": "roadmap", "content": "q4"},
        [],
    ),
    ("update_document", "I need to update a document", {}, ["doc_name", "content"]),
    (
        "schedule_meeting",
        "schedule a meeting with Dana on Tuesday at 3pm about pricing",
        {"attendee": "dana", "day": "tuesday", "time": "3", "topic": "pricing"},
        [],
    ),
    (
        "schedule_meeting",
        "set up a meeting with Sam tomorrow",
        {"attendee": "sam", "day": "tomorrow"},
        ["time", "topic"],
    ),
]

DOCUMENT_NAME = "harbor-cleanup.txt"
DOCUMENT_TEXT = (
    "Harbor cleanup report, spring.\n"
    "Section 1 worked the north pier and collected 40 bags.\n"
    "Section 2 worked the boat ramp and collected 65 bags.\n"
    "Section 3 was rained out and collected nothing.\n"
    "The next cleanup is on the first Saturday of June.\n"
    "Gloves and bags are supplied; volunteers bring their own water.\n"
)
# (question, expected found flag, text the answer must contain when found)
QUESTION_ROWS = [
    ("how many bags did section 2 collect?", True, "65"),
    ("when is the next cleanup?", True, "june"),
    ("which section was rained out?", True, "3"),
    ("what does it say about pricing tiers?", False, None),
    ("who paid for the gloves?", False, None),
]


def _templates():
    from services.slot_filling.slot_template import (
        COMMENT_ISSUE_TEMPLATE,
        DOCUMENT_UPDATE_TEMPLATE,
        MEETING_TEMPLATE,
    )

    return {t.name: t for t in (COMMENT_ISSUE_TEMPLATE, DOCUMENT_UPDATE_TEMPLATE, MEETING_TEMPLATE)}


def _category_rows():
    # Arch (mail 01M9W0YC0J): these thirteen are toy lines, not the classifier's table.
    # The classifier is scored by classifier_rendered.py on the routing corpus. They
    # run here only when asked for, as an extra column outside the bar.
    if os.environ.get("WITH_CATEGORY_EXAMPLES") != "1":
        return []
    sys.path.insert(0, str(ROOT / "tests" / "intent"))
    from test_constants import CATEGORY_EXAMPLES

    return [(phrase, name.lower()) for name, phrase in CATEGORY_EXAMPLES.items()]


def planned_calls() -> int:
    return (len(SLOT_ROWS) + len(QUESTION_ROWS) + len(_category_rows())) * SAMPLES


def _slot_verdict(got: dict, want: dict, absent: list):
    shown = {k: str(v)[:40] for k, v in sorted(got.items()) if v not in (None, "")}
    ok = all(text in str(got.get(slot) or "").lower() for slot, text in want.items())
    ok = ok and not any(got.get(slot) not in (None, "") for slot in absent)
    return ok, str(shown)


async def run(out: Path):
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.document_handlers import (
        QUESTION_PROMPT,
        QuestionReplyUnreadable,
        _read_question_reply,
    )
    from services.llm.clients import LLMClient
    from services.llm.config import LLMProvider, resolve_model
    from services.slot_filling.slot_extractor import extract_slots

    llm = LLMClient()
    llm._config_service.get_default_provider = lambda user_id=None: "anthropic"
    templates = _templates()
    categories = _category_rows()
    model = resolve_model(LLMProvider.ANTHROPIC, "slot_extraction").value
    lines = [
        f"# Issue 2568: default-tier program-checked calls x{SAMPLES} on `{model}` (Anthropic)",
        "",
        f"Rows: slot extraction {len(SLOT_ROWS)}, document question reply "
        f"{len(QUESTION_ROWS)}, intent classification {len(categories)}. "
        "Layer: each call's one model call.",
        "",
    ]
    totals = {}

    async def table(title, rows, sample):
        lines.extend([f"## {title}", "", "| row | passes | outcomes |", "|---|---|---|"])
        passed_rows = 0
        for label, row in rows:
            seen = collections.Counter()
            passes = 0
            for _ in range(SAMPLES):
                try:
                    ok, outcome = await sample(row)
                except Exception as error:  # a miss, named by its type; never hidden
                    ok, outcome = False, f"error:{type(error).__name__}"
                passes += 1 if ok else 0
                seen[outcome] += 1
            passed_rows += 1 if passes == SAMPLES else 0
            cell = "; ".join(f"{k} x{v}" for k, v in sorted(seen.items()))
            lines.append(f"| {label} | {passes} of {SAMPLES} | {cell} |")
        lines.append("")
        totals[title] = (passed_rows, len(rows))

    async def slot_sample(row):
        name, message, want, absent = row
        got = await extract_slots(message, templates[name], llm, user_id=None)
        return _slot_verdict(got, want, absent)

    async def question_sample(row):
        question, want_found, want_text = row
        reply = await llm.complete(
            task_type="question_answering",
            prompt=QUESTION_PROMPT.format(
                filename=DOCUMENT_NAME, content=DOCUMENT_TEXT, question=question
            ),
            response_format={"type": "json_object"},
            user_id=None,
        )
        try:
            answer, found = _read_question_reply(reply)
        except QuestionReplyUnreadable:
            return False, "unreadable reply"
        ok = found is want_found and (want_text is None or want_text in answer.lower())
        return ok, f"found={found}" + ("" if ok or not want_text else ", answer lacks it")

    classifier = IntentClassifier(llm_service=llm)

    async def category_sample(row):
        phrase, want = row
        intent, _reasoning = await classifier._classify_with_reasoning(phrase, user_id=None)
        got = intent.category.value
        return got == want, got

    await table(
        "slot extraction",
        [(f"{r[0]}: {r[1]}", r) for r in SLOT_ROWS],
        slot_sample,
    )
    await table("document question reply", [(r[0], r) for r in QUESTION_ROWS], question_sample)
    if categories:
        await table(
            "intent classification (extra column, outside the bar)",
            [(f"{want}: {phrase}", (phrase, want)) for phrase, want in categories],
            category_sample,
        )
    lines.append("## Rows that passed all of their samples")
    lines.append("")
    for title, (passed, count) in totals.items():
        lines.append(f"- {title}: {passed} of {count}")
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    from dev_key_binding import developer_keys_bound

    parser = argparse.ArgumentParser()
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dry-run", action="store_true", help="count the calls; send none")
    args = parser.parse_args()
    if args.dry_run:
        print(f"DRY RUN: {planned_calls()} planned calls, {SAMPLES} samples a row; none sent")
        raise SystemExit(0)
    with developer_keys_bound(
        providers=("anthropic",),
        max_usd=args.max_usd,
        planned_calls=planned_calls(),
        require=True,
    ):
        asyncio.run(run(Path(args.out)))
