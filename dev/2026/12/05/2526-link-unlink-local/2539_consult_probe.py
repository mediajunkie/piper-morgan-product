"""Issue 2539: what the armed-turn consult returns for the which-project answers, per provider."""
import asyncio, os, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd())); sys.path.insert(0, str(Path.cwd() / "scripts"))
from dev_key_binding import developer_keys_bound
PROVIDER = os.environ["PROVIDER"]
TEXTS = ["Launch", "Harbor", "link it to Launch", "Side Quest", "show my projects"]

async def main():
    from services.intent.intent_service import IntentService
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.workflow_entries import register_default_workflows
    from services.intent_service.armed_turn_consult import classify_armed_reply
    from services.llm import clients as llm_clients
    real = llm_clients.LLMClient.complete
    async def forced(self, *a, **kw):
        self._config_service.get_default_provider = lambda user_id=None: PROVIDER
        return await real(self, *a, **kw)
    llm_clients.LLMClient.complete = forced
    register_default_workflows()
    svc = IntentService(intent_classifier=IntentClassifier(llm_service=llm_clients.LLMClient()))
    SUMMARY = os.environ.get("SUMMARY") or None
    for flag in ((False,) if SUMMARY else (False, True)):
        for t in TEXTS:
            for n in range(int(os.environ.get("N", "2"))):
                d = await classify_armed_reply(t, None, session_id="probe", intent_service=svc,
                    answering_operations=frozenset({"link_repo"}), confirm_bare_reads=flag, pending_offer_summary=SUMMARY)
                print(f"PROBE summary={bool(SUMMARY)} bare_reads={flag} | {t!r} | {d.outcome.value} | op={d.operation} conf={d.confidence} reason={d.reason} args={d.args} | {(d.rationale or '')[:90]!r}")

with developer_keys_bound(providers=[PROVIDER], max_usd=float(os.environ["MAX_USD"]), planned_calls=40, require=True):
    asyncio.run(main())
