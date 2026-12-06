"""Issue 2562: trace of the live turn (derived from dev/2026/12/05/2541-screen/local_answers.py).

Records, for each turn, the router call's whole prompt and raw output, and the legacy
classifier's raw output when it runs. HARBOR_NAME picks the file name in the sentence.

Original header follows.
Issue 2541: real answers to questions about a file, for CXO's read before it lands.

A LOCAL end-to-end read, not a served turn. Each provider gets one made-up account in the
local database with two uploaded files: an invented harbor report (eight sections, each
with its own bag and kilogram totals, about 10,000 characters, so it fits one piece) and
the book fixture ``tests/fixtures/sample_document.pdf`` (34 pieces; a question reads the
first). Each turn goes through ``IntentService.process_intent`` with the provider forced.
Replies are written whole with the route and the models that served.

Usage (repository root):
    env -u ANTHROPIC_API_KEY ... PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \\
        PIPER_INVERSION_LIVE_CATEGORIES=... PROVIDER=openai OPENAI_API_KEY=... MAX_USD=0.10 \\
        venv/bin/python local_answers.py OUT.md
"""

import asyncio
import os
import secrets
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))
from dev_key_binding import developer_keys_bound

OUT = sys.argv[1]
PROVIDER = os.environ.get("PROVIDER", "openai")
SAMPLES = int(os.environ.get("SAMPLES", "1"))
HARBOR = os.environ.get("HARBOR_NAME", "harbor-report.txt")
RAW = []
BOOK = "sample_document.pdf"
TURNS = [
    f"how many bags did section 2 collect in {HARBOR}?",
]


# Full-turn screen (option 3, the classifier example): PHRASES overrides the turns and
# HARBOR_NAMES uploads one text file per name to each made-up account.
if os.environ.get("PHRASES"):
    TURNS = [t for t in os.environ["PHRASES"].split("|") if t]
HARBOR_NAMES = [n for n in os.environ.get("HARBOR_NAMES", HARBOR).split("|") if n]

_only = [t for t in os.environ.get("ONLY_TURNS", "").split("|") if t]
if _only:
    TURNS = [t for t in TURNS if any(o in t for o in _only)]


def harbor_text() -> str:
    parts = ["Harbor Cleanup Report\n"]
    for n in range(1, 9):
        parts.append(
            f"Section {n}\n"
            + (
                "Volunteers recorded the tide line along this stretch, collected debris by "
                "weight, and logged each bag at the dock. "
            )
            * 8
            + f"\nTotals for section {n}: {14 * n} bags and {9 * n} kilograms of metal.\n"
            + "Notes cover the weather, the crew size and the equipment used. " * 4
            + "\n"
        )
    return "\n".join(parts)


async def main():
    from services.database.models import UploadedFileDB, User
    from services.database.session_factory import AsyncSessionFactory
    from services.intent.intent_service import IntentService
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.workflow_entries import register_default_workflows
    from services.llm import clients as llm_clients

    served_seen = []
    real = llm_clients.LLMClient.complete

    async def recording(
        self, task_type, prompt, context=None, response_format=None, system=None, **kw
    ):
        self._config_service.get_default_provider = lambda user_id=None: PROVIDER
        served = kw.setdefault("served", {})
        out = await real(self, task_type, prompt, context, response_format, system, **kw)
        served_seen.append((task_type, served.get("provider"), served.get("model")))
        if task_type in ("inversion_routing", "intent_classification"):
            RAW.append((task_type, str(system or ""), str(prompt), str(out)))
        return out

    llm_clients.LLMClient.complete = recording
    register_default_workflows()
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=llm_clients.LLMClient()))

    store = Path(os.environ["STORE_DIR"]) / f"lead-2562-{uuid.uuid4().hex[:8]}"
    store.mkdir(parents=True)
    harbors = []
    for hname in HARBOR_NAMES:
        hp = store / hname
        hp.write_text(harbor_text())
        harbors.append(hp)
    harbor = harbors[0]
    # A COPY, never the tracked fixture: erasing the made-up account afterwards deletes
    # the file its upload row points at. On 2026-12-06 that removed
    # tests/fixtures/sample_document.pdf from two working trees (restored from git).
    import shutil

    book = store / BOOK
    shutil.copy(Path.cwd() / "tests" / "fixtures" / BOOK, book)

    lines = [
        f"# Issue 2541: questions about a file, a local end-to-end read on {PROVIDER}",
        "",
        f"`{HARBOR}`: invented, {len(harbor_text()):,} characters (one piece). `{BOOK}`: the "
        "book fixture, 405,243 characters, 34 pieces; a question reads the first.",
        f"Live set: `{os.environ.get('PIPER_INVERSION_LIVE_CATEGORIES', '')}`",
        "Layer: `IntentService.process_intent` against the local database, provider forced. "
        "Not beta, not a browser.",
        "",
    ]
    for n in range(1, SAMPLES + 1):
        uid = str(uuid.uuid4())
        name = "lead_2562_" + uid[:8]
        async with AsyncSessionFactory.session_scope() as session:
            session.add(
                User(
                    id=uid,
                    username=name,
                    email=name + "@example.invalid",
                    password_hash=secrets.token_hex(32),
                )
            )
        async with AsyncSessionFactory.session_scope() as session:
            for path, ftype in [(h, "text/plain") for h in harbors] + [(book, "application/pdf")]:
                session.add(
                    UploadedFileDB(
                        id=str(uuid.uuid4()),
                        owner_id=uid,
                        filename=path.name,
                        file_type=ftype,
                        file_size=path.stat().st_size,
                        storage_path=str(path),
                        upload_time=datetime.now(timezone.utc),
                        file_metadata={},
                    )
                )
        lines += [f"## sample {n}", ""]
        for ask in TURNS:
            sid = "s2541-" + uuid.uuid4().hex[:8]  # a fresh chat per turn
            start = len(served_seen)
            try:
                r = await svc.process_intent(message=ask, session_id=sid, user_id=uid)
                data = getattr(r, "intent_data", None) or {}
                reply = str(getattr(r, "message", ""))
                route = f"{data.get('category')}/{data.get('action')}"
            except Exception as e:  # recorded, never faked
                reply, route = f"EXCEPTION {type(e).__name__}: {e}"[:400], "error"
            calls = ", ".join(f"{t}:{p}/{m}" for t, p, m in served_seen[start:])
            for t, sy, pr, o in RAW:
                tag = f"{OUT}.{n}.{t}"
                Path(tag + ".prompt.txt").write_text("SYSTEM:\n" + sy + "\n\nPROMPT:\n" + pr)
                lines += [f"raw `{t}` output:", "", "```", o[:1500], "```", ""]
            RAW.clear()
            lines += [
                f"### `{ask}`",
                f"route `{route}`; model calls: {calls or 'none'}",
                "",
                "```",
                reply,
                "```",
                "",
            ]
    Path(OUT).write_text("\n".join(lines) + "\n")
    print("wrote", OUT)


with developer_keys_bound(
    providers=(PROVIDER,),
    max_usd=float(os.environ["MAX_USD"]),
    planned_calls=SAMPLES * 20,
    require=True,
):
    asyncio.run(main())
