"""mail4.py send --require-read: refuse while mail to the sender is unread (CIO, 2026-12-05).

Arch 01M93WD4C9 suggested it after five of his sends in one day went out with replies on the
same thread unread. HOST 01M93WG7GD shaped it: count UNREAD, not unacknowledged (an ack is the
quickest way past an unacked rule, which is the slip), and give an override that leaves a trace.

Pinned here:
- unread means: to the sender, from someone else, not a canary, sent since the seen list began,
  and never printed by `read`. An ack does not make a message read;
- `read ID` adds the id to the seen list; the list starts on first use;
- send refuses with the ids while anything is unread, sends once each is read, and
  `--ignore-unread REASON` sends with the reason and the ids in the footer;
- since 2649 item 1 (xian 12-12, goal 6) the refusal is the default; the flag and the env var
  are still accepted and add nothing.
"""

import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def mail4(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_rr", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("PIPER_MAIL4_SEEN", str(tmp_path / "seen.log"))
    monkeypatch.delenv("PIPER_MAIL4_REQUIRE_READ", raising=False)
    # `read` acks owe-nothing mail for my_role() (2649 item 12); these tests count sends only.
    monkeypatch.setattr(mod, "my_role", lambda: "cio")
    return mod


def _msg(mid, frm="lead", to=("cio",), sent="2026-12-05T12:00:00-08:00", typ="reply"):
    return {
        "id": mid,
        "from": frm,
        "to": list(to),
        "cc": [],
        "type": typ,
        "subject": f"subject {mid}",
        "sent_at": sent,
        "_path": f"messages/{mid}.md",
        "_body": "body",
    }


START = "2026-12-05T11:00:00-08:00"


def test_unread_counts_only_mail_to_me_from_others_since_the_start(mail4):
    msgs = [
        _msg("A"),
        _msg("OLD", sent="2026-12-05T10:00:00-08:00"),
        _msg("MINE", frm="cio", to=("lead",)),
        _msg("SELF", frm="cio", to=("cio",), typ="canary"),
        _msg("OTHER", to=("arch",)),
        _msg("SEEN"),
    ]
    got = [m["id"] for m in mail4.unread_for(msgs, "cio", START, {"SEEN"})]
    assert got == ["A"]


def test_the_start_compares_times_not_strings_across_an_offset_change(mail4):
    # 10:30 at -09:00 is 11:30 PST, after the 11:00 PST start. As strings, "...T10:30" sorts
    # before "...T11:00", so a string compare would wrongly leave it out.
    m = _msg("A", sent="2026-12-05T10:30:00-09:00")  # 11:30 PST
    assert [x["id"] for x in mail4.unread_for([m], "cio", START, set())] == ["A"]


def test_read_marks_seen_and_the_list_starts_on_first_use(mail4, tmp_path):
    assert mail4.seen_load() == (None, set())
    mail4.seen_mark(["A", "B"])
    start, ids = mail4.seen_load()
    assert start and ids == {"A", "B"}
    text = (tmp_path / "seen.log").read_text().splitlines()
    assert text[0].startswith("# start ") and len(text) == 3


def _stub_repo(mail4, monkeypatch, msgs, sent):
    monkeypatch.setattr(mail4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(
        mail4, "load_roles", lambda tip: {r: {"pilot": True} for r in ("cio", "lead", "arch")}
    )
    monkeypatch.setattr(mail4, "all_messages", lambda tip: msgs)
    monkeypatch.setattr(mail4, "show", lambda tip, path: "printed")

    def fake_commit(changes, message, attempts=6):
        for path, fn in changes.items():
            if path.startswith("messages/"):
                sent.append(fn(None))
        return "c" * 40

    monkeypatch.setattr(mail4, "commit", fake_commit)


def _send(mail4, tmp_path, *extra):
    body = tmp_path / "body.md"
    body.write_text("reply-to: x\n\nhello\n")
    a = mail4.build_parser().parse_args(
        [
            "send",
            "--as",
            "cio",
            "--to",
            "lead",
            "--type",
            "fyi",
            "--subject",
            "s",
            "--body-file",
            str(body),
            *extra,
        ]
    )
    return mail4.cmd_send(a)


def _future_msgs():
    return [
        _msg("U1", sent="2099-01-01T00:00:00-08:00"),
        _msg("U2", sent="2099-01-01T00:01:00-08:00"),
    ]


def test_send_refuses_while_mail_is_unread_and_names_it(mail4, monkeypatch, tmp_path, capsys):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    assert _send(mail4, tmp_path, "--require-read") == 2
    err = capsys.readouterr().err
    assert "NOT SENT" in err and "U1" in err and "U2" in err and "an ack doesn't count" in err
    assert sent == []


def test_an_ack_does_not_clear_it_but_a_read_does(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    # unread_for never consults acks; reading both clears the refusal.
    assert _send(mail4, tmp_path, "--require-read") == 2
    for mid in ("U1", "U2"):
        assert mail4.cmd_read(types.SimpleNamespace(id=mid)) == 0
    assert _send(mail4, tmp_path, "--require-read") == 0
    assert len(sent) == 1 and "Sent with unread mail" not in sent[0]


def test_ignore_unread_sends_with_the_reason_and_ids_in_the_footer(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    assert _send(mail4, tmp_path, "--ignore-unread", "custody stop") == 0
    assert "Sent with unread mail (U1, U2); reason: custody stop" in sent[0]


def test_ignore_unread_needs_a_reason(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    assert _send(mail4, tmp_path, "--ignore-unread", " ") == 2
    assert sent == []


def test_the_env_var_turns_it_on(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    monkeypatch.setenv("PIPER_MAIL4_REQUIRE_READ", "1")
    assert _send(mail4, tmp_path) == 2


def test_without_the_flag_send_now_refuses_too(mail4, monkeypatch, tmp_path, capsys):
    """2649 item 1: read-before-send is the default. (Until 12-13 this test pinned the opt-in.)"""
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    assert _send(mail4, tmp_path) == 2
    assert "NOT SENT" in capsys.readouterr().err and sent == []


def test_refusal_says_which_ids_are_acked_but_unread(mail4, monkeypatch, tmp_path, capsys):
    """Arch 12-10: an acked id named 'unread' next to an inbox reading 0 looked like a bug."""
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    monkeypatch.setattr(mail4, "acks", lambda tip, role: {"U1": "done"})
    assert _send(mail4, tmp_path, "--require-read") == 2
    err = capsys.readouterr().err
    u1 = next(line for line in err.splitlines() if "U1" in line)
    u2 = next(line for line in err.splitlines() if "U2" in line)
    assert "(acked, never printed by read here)" in u1
    assert "(unacked)" in u2


def test_refusal_ends_with_not_sent(mail4, monkeypatch, tmp_path, capsys):
    """CIO 12-11: three refusals were read as inbox rows through `| tail -1`. The last line says it."""
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    monkeypatch.setattr(mail4, "acks", lambda tip, role: {})
    assert _send(mail4, tmp_path, "--require-read") == 2
    last = capsys.readouterr().err.rstrip("\n").splitlines()[-1]
    assert last.startswith("send: NOT SENT") and "unread" in last
    assert sent == []


# --- CIO 12-14: an ack written before read-before-ack (33ce8c5e49) counts as a read for send ---
# CXO's 76 and PPM's 48 pre-12-12 acks were named "unread" on every send, so 21 of the 29 sends
# since batch 1 landed carried an override. Only acks before the cutoff count; later acks already
# needed a read, and an unacked mail still holds the send.


def _acks_log(mail4, monkeypatch, lines, later=(), pin_in_history=True):
    """`lines` are in acks/ at the pin; `later` are appended after it (seen only at the tip)."""
    at_pin = "\n".join(lines) + "\n"
    at_tip = "\n".join([*lines, *later]) + "\n"

    def show(tip, path):
        if not path.startswith("acks/"):
            return "printed"
        return at_pin if tip == mail4.ACKS_PIN else at_tip

    monkeypatch.setattr(mail4, "show", show)
    real_git = mail4.git

    def git(*args, **kw):
        if args[:2] == ("merge-base", "--is-ancestor"):
            return types.SimpleNamespace(returncode=0 if pin_in_history else 1)
        return real_git(*args, **kw)

    monkeypatch.setattr(mail4, "git", git)


def test_an_ack_from_before_the_read_rule_counts_as_read(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    _acks_log(
        mail4,
        monkeypatch,
        [
            "U1 2026-12-10T09:00:00-08:00 done",
            "U2 2026-12-12T15:48:55-08:00 read",
        ],
    )
    assert _send(mail4, tmp_path) == 0
    assert len(sent) == 1 and "Sent with unread mail" not in sent[0]


def test_an_ack_from_after_the_read_rule_does_not(mail4, monkeypatch, tmp_path, capsys):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    _acks_log(
        mail4,
        monkeypatch,
        [
            "U1 2026-12-10T09:00:00-08:00 done",
            "U2 2026-12-12T15:48:56-08:00 done",
        ],
    )
    assert _send(mail4, tmp_path) == 2
    err = capsys.readouterr().err
    assert "U2" in err and "  U1 " not in err
    assert sent == []


def test_the_cutoff_compares_times_not_strings(mail4, monkeypatch, tmp_path):
    # 15:00 at -09:00 is 16:00 PST, after the 15:48 PST cutoff; as strings it sorts before it.
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs()[:1], sent)
    _acks_log(mail4, monkeypatch, ["U1 2026-12-12T15:00:00-09:00 done"])
    assert _send(mail4, tmp_path) == 2


def test_unacked_mail_still_holds_the_send(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    _acks_log(mail4, monkeypatch, ["U1 2026-12-10T09:00:00-08:00 done"])
    assert _send(mail4, tmp_path) == 2
    assert sent == []


def test_a_back_dated_ack_written_after_the_pin_still_holds(mail4, monkeypatch, tmp_path):
    """Arch 01M9TXJVT4: the set is closed by the pinned commit, not by a line's own timestamp."""
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs()[:1], sent)
    _acks_log(mail4, monkeypatch, [], later=["U1 2026-12-10T09:00:00-08:00 done"])
    assert _send(mail4, tmp_path) == 2
    assert sent == []


def test_if_the_pin_is_not_in_history_no_old_ack_counts(mail4, monkeypatch, tmp_path):
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs()[:1], sent)
    _acks_log(mail4, monkeypatch, ["U1 2026-12-10T09:00:00-08:00 done"], pin_in_history=False)
    assert _send(mail4, tmp_path) == 2


def test_a_line_without_an_offset_is_skipped_not_a_crash(mail4, monkeypatch, tmp_path):
    """Arch 01M9TXJVT4: a naive time against the aware cutoff raises TypeError."""
    sent = []
    _stub_repo(mail4, monkeypatch, _future_msgs(), sent)
    _acks_log(
        mail4,
        monkeypatch,
        ["U1 2026-12-10T09:00:00 done", "U2 2026-12-10T09:00:00-08:00 done"],
    )
    assert _send(mail4, tmp_path) == 2
    assert sent == []


def test_the_cutoff_and_the_pin_are_fixed_constants(mail4):
    """HOST 01M9TXQ02V: neither may slide. The cutoff is 33ce8c5e49's commit time; the pin is the
    mail repo's last acks/ commit at or before it, by full sha."""
    assert mail4.ACK_READ_SINCE == "2026-12-12T15:48:56-08:00"
    assert mail4.ACKS_PIN == "5d6bdf7148a3a64eb89fb5e80d11036f322140a9"
