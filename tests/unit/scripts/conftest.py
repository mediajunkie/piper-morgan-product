"""Every test in this folder gets its own empty spend ledger.

``scripts/dev_key_binding.py`` keeps one ledger for all seats under ``~/.piper-shared/``
(the OpenAI day ceiling, 2026-12-04). A test must never read or write that file, so the
module's path is pointed at a fresh empty file in the test's own temporary folder.
"""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture(autouse=True)
def own_spend_ledger(tmp_path, monkeypatch):
    import dev_key_binding as binder

    ledger = tmp_path / "llm-spend-ledger.jsonl"
    ledger.touch(mode=0o600)
    monkeypatch.setattr(binder, "SPEND_LEDGER_PATH", ledger)
    return ledger
