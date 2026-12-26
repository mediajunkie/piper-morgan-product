"""mail4.py: a send_only role (the duty-cycle watchdog), standing row 11l.

HOST ruled the shape (01MAQ6MZMX, 12-25), with six conditions; Arch's early read (01MAQ6QZYE) asked that
the skips be one filter on the role set, not a second code path. Pinned here:
1. a send_only role is refused in --to and --cc, named; a send from it is refused unless every
   recipient is in its sends_to; both before any write;
2. a bad sends_to fails loudly when roles.yaml loads;
3. inbox, owed and the canary refuse a send_only role, and `check` counts a real seat's overdue ack
   the same with the watchdog in roles.yaml as without it;
4. an alert cites no mail id and has no reply path; it needs no read-before-send list;
6. `--as watchdog` from a normal seat's branch is still held to sends_to.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

BASE_ROLES = {r: {"pilot": True} for r in ("exec", "cio", "lead", "arch", "host")}
WATCHDOG = {"pilot": True, "send_only": True, "sends_to": ["exec", "cio"]}


def roles_with_watchdog(**over):
    r = dict(BASE_ROLES)
    r["watchdog"] = dict(WATCHDOG, **over)
    return r


@pytest.fixture
def mail4(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_so", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("PIPER_MAIL4_SEEN", str(tmp_path / "seen.log"))
    monkeypatch.setattr(mod, "my_role", lambda: "lead")  # a normal seat's branch
    return mod


def _stub(mail4, monkeypatch, roles, msgs=(), acks=None):
    writes = []
    monkeypatch.setattr(mail4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(mail4, "load_roles", lambda tip: (mail4.check_send_only(roles), roles)[1])
    monkeypatch.setattr(mail4, "all_messages", lambda tip: list(msgs))
    monkeypatch.setattr(mail4, "acks", lambda tip, role: (acks or {}).get(role, {}))
    monkeypatch.setattr(mail4, "git_state_problems", lambda text: ([], []))

    def fake_commit(changes, message, attempts=6):
        writes.append(dict((p, fn(None)) for p, fn in changes.items()))
        return "c" * 40

    monkeypatch.setattr(mail4, "commit", fake_commit)
    monkeypatch.setattr(
        mail4, "canary", lambda role: (_ for _ in ()).throw(AssertionError("canary ran"))
    )
    return writes


def _send(mail4, tmp_path, *args, body="Stall alert (test). Role: docs. Status: stale.\n"):
    f = tmp_path / "body.md"
    f.write_text(body)
    a = mail4.build_parser().parse_args(
        ["send", "--type", "fyi", "--subject", "watchdog test", "--body-file", str(f), *args]
    )
    return mail4.cmd_send(a)


# Condition 1 ---------------------------------------------------------------------------------


def test_send_to_watchdog_refused_and_named(mail4, monkeypatch, tmp_path, capsys):
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    assert _send(mail4, tmp_path, "--as", "lead", "--to", "watchdog") == 2
    assert "watchdog" in capsys.readouterr().err
    assert writes == []


def test_watchdog_in_cc_refused(mail4, monkeypatch, tmp_path, capsys):
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    assert _send(mail4, tmp_path, "--as", "lead", "--to", "exec", "--cc", "watchdog") == 2
    assert "watchdog" in capsys.readouterr().err
    assert writes == []


def test_watchdog_to_a_third_seat_refused(mail4, monkeypatch, tmp_path, capsys):
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    assert _send(mail4, tmp_path, "--as", "watchdog", "--to", "exec", "cio", "lead") == 2
    assert "lead" in capsys.readouterr().err
    assert writes == []


def test_as_watchdog_from_a_seat_branch_still_held_to_sends_to(mail4, monkeypatch, tmp_path):
    # my_role() is lead here: --as is honour-based, so sends_to is what limits it.
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    assert _send(mail4, tmp_path, "--as", "watchdog", "--to", "arch") == 2
    assert writes == []


def test_watchdog_to_exec_and_cio_sends(mail4, monkeypatch, tmp_path, capsys):
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    assert _send(mail4, tmp_path, "--as", "watchdog", "--to", "exec", "cio") == 0
    assert len(writes) == 1
    ((path, text),) = writes[0].items()  # one file, no ack line
    assert path.startswith("messages/") and "from: watchdog" in text
    assert "- exec" in text and "- cio" in text and "in_reply_to: null" in text
    assert capsys.readouterr().out.startswith("sent ")


def test_watchdog_needs_no_seen_list(mail4, monkeypatch, tmp_path):
    _stub(mail4, monkeypatch, roles_with_watchdog())
    monkeypatch.setattr(mail4, "seen_load", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    assert _send(mail4, tmp_path, "--as", "watchdog", "--to", "exec", "cio") == 0


# Condition 4 ---------------------------------------------------------------------------------


def test_watchdog_reply_path_refused(mail4, monkeypatch, tmp_path):
    writes = _stub(mail4, monkeypatch, roles_with_watchdog())
    rc = _send(mail4, tmp_path, "--as", "watchdog", "--to", "exec", "--in-reply-to", "X")
    assert rc == 2 and writes == []


def test_watchdog_body_citing_a_mail_id_refused(mail4, monkeypatch, tmp_path):
    msg = {
        "id": "01MASF1K4JS4KN0PN29D98R5DP",
        "from": "arch",
        "to": ["lead"],
        "cc": [],
        "type": "reply",
        "subject": "s",
        "sent_at": "2026-12-26T07:20:55-08:00",
        "_path": "p",
        "_body": "b",
    }
    writes = _stub(mail4, monkeypatch, roles_with_watchdog(), msgs=[msg])
    body = "Stall alert. See 01MASF1K4JS4KN0PN29D98R5DP.\n"
    assert _send(mail4, tmp_path, "--as", "watchdog", "--to", "exec", body=body) == 2
    assert writes == []


# Condition 2 ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "over, needle",
    [
        ({"sends_to": ["exec", "ciio"]}, "'ciio'"),
        ({"sends_to": ["exec", "spec"]}, "'spec'"),
        ({"sends_to": []}, "non-empty"),
        ({"sends_to": None}, "non-empty"),
        ({"pilot": False}, "pilot"),
    ],
)
def test_bad_sends_to_fails_loudly(mail4, over, needle):
    roles = roles_with_watchdog(**over)
    roles["spec"] = {"pilot": False}
    with pytest.raises(RuntimeError) as e:
        mail4.check_send_only(roles)
    assert needle in str(e.value)


def test_sends_to_naming_a_send_only_role_fails(mail4):
    roles = roles_with_watchdog()
    roles["pager"] = {"pilot": True, "send_only": True, "sends_to": ["watchdog"]}
    with pytest.raises(RuntimeError, match="send_only role"):
        mail4.check_send_only(roles)


def test_sends_to_on_an_ordinary_role_fails(mail4):
    roles = dict(BASE_ROLES, lead={"pilot": True, "sends_to": ["exec"]})
    with pytest.raises(RuntimeError, match="only for a send_only role"):
        mail4.check_send_only(roles)


def test_todays_roles_pass(mail4):
    mail4.check_send_only(dict(BASE_ROLES, spec={"pilot": False}))  # no raise


# Condition 3 ---------------------------------------------------------------------------------


def _args(mail4, *argv):
    return mail4.build_parser().parse_args(list(argv))


def test_inbox_owed_canary_refuse_watchdog(mail4, monkeypatch, capsys):
    _stub(mail4, monkeypatch, roles_with_watchdog())
    assert mail4.cmd_inbox(_args(mail4, "inbox", "--role", "watchdog")) == 2
    assert mail4.cmd_owed(_args(mail4, "owed", "--role", "watchdog")) == 2
    assert mail4.cmd_check(_args(mail4, "check", "--canary", "--as", "watchdog")) == 2
    assert capsys.readouterr().err.count("send_only") == 3


def test_multi_role_inbox_skips_watchdog(mail4, monkeypatch, capsys):
    msg = {
        "id": "M1",
        "from": "lead",
        "to": ["exec"],
        "cc": [],
        "type": "fyi",
        "subject": "s",
        "sent_at": "2026-12-26T07:00:00-08:00",
    }
    _stub(mail4, monkeypatch, roles_with_watchdog(), msgs=[msg])
    assert mail4.cmd_inbox(_args(mail4, "inbox", "--role", "exec,watchdog", "--ids")) == 0
    assert capsys.readouterr().out.split() == ["exec", "M1"]


def _overdue_msg():
    return {
        "id": "LATE1",
        "from": "lead",
        "to": ["exec"],
        "cc": [],
        "type": "task",
        "requires_ack": True,
        "due": "2026-01-01",
        "subject": "old task",
        "sent_at": "2026-01-01T09:00:00-08:00",
        "_path": "p",
        "_body": "b",
    }


def _check_output(mail4, monkeypatch, capsys, roles):
    _stub(mail4, monkeypatch, roles, msgs=[_overdue_msg()])
    monkeypatch.setattr(mail4, "last_ack", lambda tip, r: None)
    rc = mail4.cmd_check(_args(mail4, "check"))
    return rc, capsys.readouterr().out


def test_check_counts_a_real_seats_overdue_ack_the_same(mail4, monkeypatch, capsys):
    before = _check_output(mail4, monkeypatch, capsys, dict(BASE_ROLES))
    after = _check_output(mail4, monkeypatch, capsys, roles_with_watchdog())
    assert before == after
    assert before[0] == 1 and "1 required-ack overdue" in before[1] and "exec" in before[1]
    assert "watchdog" not in after[1]


def test_load_roles_runs_the_check(mail4, monkeypatch):
    txt = "roles:\n  exec: {pilot: true}\n  watchdog: {pilot: true, send_only: true, sends_to: [exce]}\n"
    monkeypatch.setattr(mail4, "show", lambda tip, path: txt)
    with pytest.raises(RuntimeError, match="'exce'"):
        mail4.load_roles("tip")
