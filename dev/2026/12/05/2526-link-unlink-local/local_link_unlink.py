"""Issue 2526: link and unlink through chat with LINK_REPO and UNLINK_REPO live, locally.

A LOCAL end-to-end read, not a served turn. Each sample makes a new made-up account in
the local database, creates the project ``Launch`` through chat, then sends the scenario's
turns through ``IntentService.process_intent`` with the provider forced, and after each
turn reads the project's linked repositories back from the repository table. Every reply
is written whole with its route and the model calls it made.

The live set is passed in the environment by the caller and printed in the report.

Usage (repository root):
    env -u ANTHROPIC_API_KEY ... PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \\
        PIPER_INVERSION_LIVE_CATEGORIES=... PROVIDER=openai OPENAI_API_KEY=... MAX_USD=0.60 \\
        venv/bin/python local_link_unlink.py OUT.md SAMPLES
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

OUT, SAMPLES = sys.argv[1], int(sys.argv[2])
PROVIDER = os.environ.get("PROVIDER", "openai")
REPO = "pipermorgan/piper-test"
LINK = f"link {REPO} to Launch"

#: name -> turns. Every scenario starts on a fresh account that has the project Launch.
SCENARIOS = {
    "link: the 2467 hint as typed": [LINK],
    "link: corpus row 81's shape": [f"link repo {REPO} to Launch"],
    "link: corpus row 31 (no project named)": ["link mediajunkie/test-piper-morgan to the project"],
    "link: a project that does not exist": [f"link {REPO} to Harbor"],
    "link: no repository named": ["link a repo to Launch"],
    "link: no repository named, then the name alone": ["link a repo to Launch", REPO, "yes"],
    "rerun: missing repo, the answer, then yes": ["link a repo to Launch", REPO, "yes"],
    "rerun: missing repo, no to the question": ["link a repo to Launch", "no"],
    "rerun: missing repo, the answer, then no": ["link a repo to Launch", REPO, "no"],
    "rerun: missing repo, then an unrelated turn": ["link a repo to Launch", "show my todos"],
    "rerun: a project that does not exist": [f"link {REPO} to Harbor"],
    "noproject: a repository and no project, then the bare project name": [
        f"link {REPO}",
        "Launch",
    ],
    "noproject: link repo with no project": [f"link repo {REPO}"],
    # Issue 2539: the armed which-project question (CXO's bar, 01M93WZPCD).
    "2539: no project, then the project's name, then yes": [f"link {REPO}", "Launch", "yes"],
    "2539: no project, then no": [f"link {REPO}", "no"],
    "2539: no project, then show my projects": [f"link {REPO}", "show my projects"],
    "2539: no project, then an unrelated turn": [f"link {REPO}", "show my todos"],
    "2539: no project, then a name that is not a project": [f"link {REPO}", "Harbor"],
    "2539: no project, then link it to the project": [f"link {REPO}", "link it to Launch"],
    # After Arch's and CXO's rulings (01M93YBQKM, 01M93YFZF8): the three rows that failed
    # on Anthropic, a corrected name after a miss, three misses, and a two-word name.
    "2539b: the project's name, then yes": [f"link {REPO}", "Launch", "yes"],
    "2539b: a miss, then the corrected name, then yes": [f"link {REPO}", "Harbor", "Launch", "yes"],
    "2539b: three misses": [f"link {REPO}", "Harbor", "Harbour", "Harbr"],
    "2539b: link it to the project": [f"link {REPO}", "link it to Launch"],
    "2539b: a two-word project name, then yes": [
        "add a project called Side Quest",
        f"link {REPO}",
        "Side Quest",
        "yes",
    ],
    "2539b: show my projects stays released": [f"link {REPO}", "show my projects"],
    "unlink: Web's served sentence, answered no then yes": [
        LINK,
        f"unlink {REPO} from Launch",
        "no",
        f"unlink {REPO} from Launch",
        "yes",
    ],
    "unlink: corpus row 82's shape, answered yes": [LINK, f"unlink repo {REPO} from Launch", "yes"],
    "unlink: corpus row 495, answered no": [
        LINK,
        "please unlink my repository from this project",
        "no",
    ],
    "unlink: corpus row 497, answered no": [
        LINK,
        "please disconnect my repository from this project",
        "no",
    ],
    "round trip: link, unlink yes, link again": [LINK, f"unlink {REPO} from Launch", "yes", LINK],
}
ONLY = [s for s in os.environ.get("ONLY", "").split("|") if s]


async def _linked(uid):
    from services.database.repositories import ProjectRepository, RepositoryRepository
    from services.database.session_factory import AsyncSessionFactory
    from services.onboarding.portfolio_service import PortfolioService

    out = {}
    async with AsyncSessionFactory.session_scope() as session:
        portfolio = PortfolioService(ProjectRepository(session))
        for name in ("Launch", "Harbor", "Side Quest"):
            project = await portfolio.find_project_by_name(
                name=name, user_id=uid, include_archived=True
            )
            if project is None:
                continue
            repos = await RepositoryRepository(session).list_by_project(str(project.id))
            out[name] = sorted(
                str(getattr(r, "full_name", None) or getattr(r, "name", r)) for r in repos
            )
    return out


async def main():
    from services.database.models import User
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
        f"# Issue 2526: link and unlink through chat, a local end-to-end read on {PROVIDER}",
        "",
        f"{SAMPLES} samples of each scenario, each on a new made-up local account whose project `Launch` was created through chat first.",
        "",
        f"Live set for this run (`PIPER_INVERSION_LIVE_CATEGORIES`): `{os.environ.get('PIPER_INVERSION_LIVE_CATEGORIES', '')}`",
        "",
        "Layer: `IntentService.process_intent` against the local database, provider forced to the one named above. No GitHub connection on the account. Not beta, not a browser.",
        "",
    ]
    for scenario, turns in SCENARIOS.items():
        if ONLY and not any(o in scenario for o in ONLY):
            continue
        lines += [f"## {scenario}", ""]
        for n in range(1, SAMPLES + 1):
            uid = str(uuid.uuid4())
            name = "lead_2526_" + uid[:8]
            async with AsyncSessionFactory.session_scope() as session:
                session.add(
                    User(
                        id=uid,
                        username=name,
                        email=name + "@example.invalid",
                        password_hash=secrets.token_hex(32),
                    )
                )
            sid = "s2526-" + uuid.uuid4().hex[:8]
            lines += [f"### sample {n}", ""]
            for ask in ["add a project called Launch"] + turns:
                start = len(served_seen)
                try:
                    r = await svc.process_intent(message=ask, session_id=sid, user_id=uid)
                    data = getattr(r, "intent_data", None) or {}
                    reply = str(getattr(r, "message", ""))
                    route = f"{data.get('category')}/{data.get('action')}"
                except Exception as e:  # recorded, never faked
                    reply, route = f"EXCEPTION {type(e).__name__}: {e}"[:400], "error"
                calls = ", ".join(f"{t}:{p}/{m}" for t, p, m in served_seen[start:])
                linked = await _linked(uid)
                lines += [
                    f"- **{ask}** → route `{route}`; model calls: {calls or 'none'}",
                    f"  - reply: {reply!r}",
                    f"  - linked after this turn: `{linked}`",
                ]
            lines.append("")
    Path(OUT).write_text("\n".join(lines) + "\n")
    print("wrote", OUT)


with developer_keys_bound(
    providers=(PROVIDER,),
    max_usd=float(os.environ.get("MAX_USD", "0.60")),
    planned_calls=SAMPLES * 60,
    require=True,
):
    asyncio.run(main())
