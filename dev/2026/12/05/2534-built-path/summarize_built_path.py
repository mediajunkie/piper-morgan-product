"""Issue 2534: one long-file summary from the BUILT path, for CXO's read before landing.

Runs ``DocumentAnalyzer.analyze`` (the app's own extractor, splitter, map and reduce calls
and summary parser) on one file with the provider forced, and prints the summary whole,
the reading note, the models that served each call and the wall time. Not a chat turn.

Usage (repo root, env-stripped, PIPER_CREDENTIAL_STORE=db, the key named on the line):
    summarize_built_path.py FILE --provider anthropic --max-usd 0.15
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))


async def run(path: Path, provider: str):
    from services.analysis.document_analyzer import DocumentAnalyzer
    from services.llm import clients as llm_clients

    served_seen = []
    real = llm_clients.LLMClient.complete

    async def recording(
        self, task_type, prompt, context=None, response_format=None, system=None, **kw
    ):
        self._config_service.get_default_provider = lambda user_id=None: provider
        served = kw.setdefault("served", {})
        out = await real(self, task_type, prompt, context, response_format, system, **kw)
        served_seen.append((task_type, served.get("model")))
        if task_type == "document_reduce":
            print(
                f"REDUCE REPLY {len(out)} characters; starts {out[:12]!r}; ends {out[-40:]!r}; "
                f"usage {served.get('usage')}"
            )
        return out

    llm_clients.LLMClient.complete = recording
    import os

    if os.environ.get("REDUCE_MAX_TOKENS"):  # a measuring override, this process only
        from services.llm import config as llm_config

        llm_config.MODEL_CONFIGS["document_reduce"]["max_tokens"] = int(
            os.environ["REDUCE_MAX_TOKENS"]
        )
        print(f"OVERRIDE document_reduce max_tokens = {os.environ['REDUCE_MAX_TOKENS']}")
    data = path.read_bytes()
    analyzer = DocumentAnalyzer(llm_client=llm_clients.LLMClient())
    t0 = time.monotonic()
    with patch("services.file_context.storage.read_file_from_storage", return_value=data):
        result = await analyzer.analyze(str(path), filename=path.name, user_id=None)
    wall = round(time.monotonic() - t0, 1)
    print(
        f"FILE {path.name}; text characters {len(result.metadata.get('text') or '')}; wall {wall} s"
    )
    counts = {}
    for task, model in served_seen:
        counts[(task, model)] = counts.get((task, model), 0) + 1
    print("CALLS " + "; ".join(f"{t} on {m} x{n}" for (t, m), n in sorted(counts.items())))
    print(f"READING NOTE {result.metadata.get('summary_coverage')!r}")
    print("SUMMARY BEGINS")
    print(result.summary)
    print("SUMMARY ENDS")


def main():
    from dev_key_binding import developer_keys_bound

    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--provider", required=True, choices=["anthropic", "openai"])
    ap.add_argument("--max-usd", type=float, required=True)
    a = ap.parse_args()
    with developer_keys_bound(
        providers=[a.provider], max_usd=a.max_usd, planned_calls=9, require=True
    ):
        asyncio.run(run(Path(a.file), a.provider))


if __name__ == "__main__":
    main()
