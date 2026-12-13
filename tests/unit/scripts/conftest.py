"""Every test in this folder gets its own empty spend ledger.

``scripts/dev_key_binding.py`` keeps one ledger for all seats under ``~/.piper-shared/``
(the OpenAI day ceiling, 2026-12-04). A test must never read or write that file, so the
module's path is pointed at a fresh empty file in a temporary folder of its own.
"""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
sys.path.insert(0, str(SCRIPTS))


@pytest.fixture(autouse=True)
def own_spend_ledger(tmp_path_factory, monkeypatch):
    import dev_key_binding as binder

    # Its own folder, never the test's ``tmp_path``: some tests here assert that their
    # ``tmp_path`` stays empty (test_stamp_check's "outside a repo" case).
    ledger = tmp_path_factory.mktemp("spend-ledger") / "llm-spend-ledger.jsonl"
    ledger.touch(mode=0o600)
    monkeypatch.setattr(binder, "SPEND_LEDGER_PATH", ledger)
    return ledger


@pytest.fixture(autouse=True)
def approvals_are_looked_up_in_no_real_mail_repo(monkeypatch):
    """The binder checks that an approval id is a mail Exec sent, by reading the mail
    repo's clone. No test here may read that clone. By default an id of the right shape
    counts as Exec's; a test that is about the lookup replaces this or calls the real
    function against a repository of its own."""
    import dev_key_binding as binder

    real = binder.approval_is_exec_mail
    monkeypatch.setattr(
        binder,
        "approval_is_exec_mail",
        lambda mail_id: bool(mail_id and binder._MAIL_ID.match(mail_id)),
    )
    return real


@pytest.fixture(autouse=True)
def own_mail4_seen_list(tmp_path_factory, monkeypatch):
    """Since 2649 item 1 every mail4 send reads the seen list (read-before-send is the default).
    No test may read or write the worktree's real list in the git dir, so each gets a fresh path
    of its own. A test that sets PIPER_MAIL4_SEEN itself overrides this."""
    monkeypatch.setenv("PIPER_MAIL4_SEEN", str(tmp_path_factory.mktemp("mail4-seen") / "seen.log"))
