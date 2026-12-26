"""mail4.py owed: the STOP step's bound (root-cause proposal item 13, CIO 2026-12-14).

Owed means: addressed to the seat in `to:` (a cc copy is not owed), an ack required or a task or
decision request, not acked, older than --hours. Exit 1 when more than --max are owed, so the STOP
step can refuse DAY-CLOSED while a pile is building; 0 otherwise.
"""

import argparse
import datetime as dt
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
NOW = dt.datetime(2026, 12, 14, 16, 0, tzinfo=dt.timezone(dt.timedelta(hours=-8)))


@pytest.fixture
def m4(monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_owed", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "now_pt", lambda: NOW)
    return mod


def msg(mid, hours_ago, to=("cio",), cc=(), typ="fyi", ack=False):
    return {
        "id": mid,
        "from": "lead",
        "to": list(to),
        "cc": list(cc),
        "type": typ,
        "requires_ack": ack,
        "subject": f"s {mid}",
        "sent_at": (NOW - dt.timedelta(hours=hours_ago)).isoformat(),
    }


def test_what_counts_as_owed(m4):
    msgs = [
        msg("A", 30, ack=True),  # owed
        msg("B", 30, typ="task"),  # owed
        msg("C", 30, typ="decision-request"),  # owed
        msg("D", 30, typ="fyi"),  # nothing owed
        msg("E", 30, typ="reply"),  # nothing owed
        msg("F", 30, to=("arch",), cc=("cio",), typ="task", ack=True),  # a cc copy
        msg("G", 10, typ="task"),  # under 24h
        msg("H", 30, typ="task"),  # acked below
    ]
    got = [m["id"] for m in m4.owed_for(msgs, "cio", {"H"}, 24)]
    assert got == ["A", "B", "C"]


def run(m4, monkeypatch, msgs, **kw):
    monkeypatch.setattr(m4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(m4, "all_messages", lambda tip: msgs)
    monkeypatch.setattr(m4, "acks", lambda tip, role: set())
    # owed reads roles.yaml since row 11l, to refuse a send_only role.
    monkeypatch.setattr(m4, "load_roles", lambda tip: {"cio": {"pilot": True}})
    a = argparse.Namespace(role="cio", hours=kw.get("hours", 24.0), max=kw.get("max", 10))
    return m4.cmd_owed(a)


def test_exit_1_only_over_the_bound(m4, monkeypatch, capsys):
    ten = [msg(f"T{i}", 30, typ="task") for i in range(10)]
    assert run(m4, monkeypatch, ten) == 0
    assert "10 owed older than 24h (bound 10)" in capsys.readouterr().out
    assert run(m4, monkeypatch, ten + [msg("T10", 30, typ="task")]) == 1
    out = capsys.readouterr().out
    assert "over the bound (11 > 10)" in out and "T10" in out


def test_hours_and_max_are_honoured(m4, monkeypatch):
    msgs = [msg("A", 5, typ="task"), msg("B", 5, typ="task")]
    assert run(m4, monkeypatch, msgs) == 0
    assert run(m4, monkeypatch, msgs, hours=4, max=1) == 1


def test_canaries_are_not_counted(m4, monkeypatch):
    msgs = [dict(msg(f"C{i}", 30, ack=True), type="canary") for i in range(12)]
    assert run(m4, monkeypatch, msgs) == 0


def test_no_role_is_not_measured(m4, monkeypatch):
    monkeypatch.setattr(m4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(m4, "my_role", lambda: None)
    with pytest.raises(m4.Unmeasured):
        m4.cmd_owed(argparse.Namespace(role=None, hours=24.0, max=10))


def test_check_and_owed_share_one_predicate(m4, monkeypatch, capsys):
    """Arch 01M9VH4TFR: check drops cc copies from overdue; one predicate, so the two can't drift."""
    cc_copy = dict(msg("CC", 48, to=("arch",), cc=("web",), typ="task", ack=True), due="2026-12-12")
    mine = dict(msg("TO", 48, to=("web",), typ="task", ack=True), due="2026-12-12")
    monkeypatch.setattr(m4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(
        m4, "load_roles", lambda tip: {"web": {"pilot": True}, "arch": {"pilot": True}}
    )
    monkeypatch.setattr(m4, "all_messages", lambda tip: [cc_copy, mine])
    monkeypatch.setattr(m4, "acks", lambda tip, role: set())
    monkeypatch.setattr(m4, "last_canary", lambda every, r: None)
    monkeypatch.setattr(m4, "last_ack", lambda tip, r: None)
    m4.cmd_check(argparse.Namespace(canary=False, as_role=None))
    out = capsys.readouterr().out
    assert "OVERDUE web: TO" in out and "OVERDUE web: CC" not in out
    assert "OVERDUE arch: CC" in out
    assert m4.owes(cc_copy, "web", set()) is False and m4.owes(mine, "web", set()) is True
