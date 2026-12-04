"""Issue 2506: does `make handle mean mark it done` complete a todo on OpenAI?

A LOCAL end-to-end read, not a served turn. Each sample makes a new made-up account in
the local database, adds two todos through chat, sends the sentence through
``IntentService.process_intent`` with the provider forced to OpenAI, and then reads the
account's todos back from the todo service (open and completed). Every reply is written
whole with its route.

The live set is passed in the environment by the caller and printed in the report: the
result holds only for an account where those operations are live.

Usage (repository root):
    env -u ANTHROPIC_API_KEY ... PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \\
        PIPER_INVERSION_LIVE_CATEGORIES=... OPENAI_API_KEY=... \\
        venv/bin/python dev/2026/12/04/2505-classifier-measurement/served_path_local_2506.py OUT.md SAMPLES "sentence"
"""

import asyncio
import os
import secrets
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))
from dev_key_binding import developer_keys_bound

OUT, SAMPLES, SENTENCE = sys.argv[1], int(sys.argv[2]), sys.argv[3]
PROVIDER = os.environ.get("PROVIDER", "openai")
#: SETUP turns sent before the sentence (after the two todos), separated by "|".
SETUP = [t for t in os.environ.get("SETUP", "").split("|") if t]
#: AFTER turns sent after "show my todos", separated by "|".
AFTER = [t for t in os.environ.get("AFTER", "").split("|") if t]
#: The two todos added through chat, separated by "|" (default: the 2506 pair).
TODOS = [t for t in os.environ.get("TODOS", "").split("|") if t] or [
    "zz handle the vendor call",
    "zz review the plan",
]


async def main():
    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory
    from services.intent.intent_service import IntentService
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.workflow_entries import register_default_workflows
    from services.llm import clients as llm_clients

    served_seen = []
    real = llm_clients.LLMClient.complete

    async def recording(self, task_type, prompt, context=None, response_format=None, system=None, **kw):
        self._config_service.get_default_provider = lambda user_id=None: PROVIDER
        served = kw.get("served")
        if served is None:
            served = {}
            kw["served"] = served
        out = await real(self, task_type, prompt, context, response_format, system, **kw)
        served_seen.append((task_type, served.get("provider"), served.get("model")))
        return out

    llm_clients.LLMClient.complete = recording
    register_default_workflows()
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=llm_clients.LLMClient()))
    lines = [
        f"# Issue 2506: a local end-to-end read on {PROVIDER}",
        "",
        f"Sentence: `{SENTENCE}`. {SAMPLES} samples, each on a new made-up local account with two todos added through chat: "
        + ", ".join(f"`{t}`" for t in TODOS)
        + ".",
        "",
        f"Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `{os.environ.get('PIPER_INVERSION_LIVE_CATEGORIES', '')}`",
        "",
        "Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. Not beta, not a browser.",
        "",
    ]
    for n in range(1, SAMPLES + 1):
        uid = str(uuid.uuid4())
        name = "lead_2506_" + uid[:8]
        async with AsyncSessionFactory.session_scope() as session:
            session.add(
                User(id=uid, username=name, email=name + "@example.invalid", password_hash=secrets.token_hex(32))
            )
        sid = "s2506-" + uuid.uuid4().hex[:8]
        lines += [f"## sample {n}", ""]
        for ask in [f"add a todo: {t}" for t in TODOS] + SETUP + [SENTENCE, "show my todos"] + AFTER:
            start = len(served_seen)
            r = await svc.process_intent(message=ask, session_id=sid, user_id=uid)
            data = getattr(r, "intent_data", None) or {}
            calls = ", ".join(f"{t}:{p}/{m}" for t, p, m in served_seen[start:])
            lines += [
                f"- **{ask}** → route `{data.get('category')}/{data.get('action')}`"
                + (" (router targets)" if data.get("router_targets") else "")
                + f"; model calls: {calls or 'none'}",
                f"  - reply: {str(getattr(r, 'message', ''))!r}",
            ]
        todos = await svc.todo_handlers.todo_service.list_todos(user_id=uuid.UUID(uid), include_completed=True)
        lines.append("- **todos read back from the service:**")
        for t in todos:
            lines.append(f"  - `{t.text}` completed={getattr(t, 'completed', None)} status={getattr(t, 'status', None)}")
        lines.append("")
    Path(OUT).write_text("\n".join(lines) + "\n")
    print("wrote", OUT)


with developer_keys_bound(
    providers=(PROVIDER,),
    max_usd=float(os.environ.get("MAX_USD", "0.60")),
    planned_calls=SAMPLES * 8,
    require=True,
):
    asyncio.run(main())
