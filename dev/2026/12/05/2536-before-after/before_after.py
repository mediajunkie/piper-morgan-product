"""Issue 2536: one summary and two document questions, as the app builds them, on the
source tree this runs from (cwd). Run once on main (before) and once on the fix's
branch (after); the model each call was served by is recorded.

The summary goes through ``DocumentAnalyzer._summarize_text`` (the one summarize step
every document type takes). The questions use the prompt ``document_handlers`` builds
(the first 4,000 characters, the same instructions) and the same task name,
``question_answering``. Layer: the app's own calls from a script. Not a served turn.

Usage (the tree's root, env-stripped, PIPER_CREDENTIAL_STORE=db, key on the line):
    before_after.py OUT.md --max-usd 0.20
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

FILE = "tests/fixtures/chapter.pdf"
QUESTIONS = [
    "According to this document, what is every product manager's core responsibility?",
    "What does this document say about pricing tiers?",
]


async def run(out: str) -> None:
    from services.analysis.document_analyzer import DocumentAnalyzer, extract_document_text
    from services.llm import clients as llm_clients

    served_seen = []
    real = llm_clients.LLMClient.complete

    async def recording(self, task_type, prompt, context=None, response_format=None, system=None, **kw):
        self._config_service.get_default_provider = lambda user_id=None: "anthropic"
        served = kw.get("served")
        if served is None:
            served = {}
            kw["served"] = served
        result = await real(self, task_type, prompt, context, response_format, system, **kw)
        served_seen.append((task_type, served.get("provider"), served.get("model")))
        return result

    llm_clients.LLMClient.complete = recording
    client = llm_clients.LLMClient()
    path = Path(FILE)
    text = extract_document_text(path.read_bytes(), filename=path.name)
    lines = [
        "# Issue 2536: a summary and two document questions",
        "",
        f"File: `{FILE}` ({len(text)} characters of text). Provider: anthropic.",
        "",
    ]
    analyzer = DocumentAnalyzer(llm_client=client)
    summary, findings, read_by_model = await analyzer._summarize_text(text, user_id=None)
    lines += [
        "## Summary",
        "",
        f"Served by: `{served_seen[-1][1]}/{served_seen[-1][2]}` (task `{served_seen[-1][0]}`). read_by_model={read_by_model}",
        "",
        summary,
        "",
    ]
    for question in QUESTIONS:
        prompt = f"""You are answering a question about a document.

Document content:
{text[:4000]}  # Limit to avoid token overflow

User question: {question}

Answer based ONLY on the document content above.
Cite specific sections when possible.
If the answer is not in the document, say so clearly."""
        answer = await client.complete(task_type="question_answering", prompt=prompt)
        lines += [
            f"## Question: {question}",
            "",
            f"Served by: `{served_seen[-1][1]}/{served_seen[-1][2]}` (task `{served_seen[-1][0]}`).",
            "",
            str(answer),
            "",
        ]
    Path(out).write_text("\n".join(lines) + "\n")
    print("wrote", out)


def main():
    from dev_key_binding import developer_keys_bound

    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--max-usd", type=float, required=True)
    a = ap.parse_args()
    with developer_keys_bound(providers=["anthropic"], max_usd=a.max_usd, planned_calls=3, require=True):
        asyncio.run(run(a.out))


if __name__ == "__main__":
    main()
