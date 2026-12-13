"""mail4.py ack: refuse an id `read` never printed in this worktree (CIO, 2026-12-12).

Exec 01M9P934W2 asked for it after acking unread mail from loops three times on 12-12; HOST
01M9P99VMV agreed (same model as send --require-read: an ack is not a read).

Pinned here:
- ack of an id never printed by `read` here exits 2, names the id, and writes nothing;
- `read ID` then `ack ID` succeeds, with no override text in the ack line;
- `--unread-ok REASON` acks anyway and writes `[acked unread: REASON]` into the ack line;
- an empty reason is no override;
- mail sent before the seen list began, and canaries, are exempt (as for send);
- with no seen list at all, the ack is refused.
"""

import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
START = "2026-12-12T09:00:00-08:00"


@pytest.fixture
def mail4(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_ack", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("PIPER_MAIL4_SEEN", str(tmp_path / "seen.log"))
    msgs = [
        _msg("NEW"),
        _msg("OLD", sent="2026-12-12T08:00:00-08:00"),
        _msg("CAN", frm="cio", typ="canary"),
    ]
    writes = []

    def fake_commit(files, message):
        old = ""
        for path, fn in files.items():
            writes.append((path, fn(old)))
        return "c0ffee1234567890"

    monkeypatch.setattr(mod, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(mod, "all_messages", lambda tip: msgs)
    monkeypatch.setattr(mod, "show", lambda tip, path: f"shown {path}")
    monkeypatch.setattr(mod, "commit", fake_commit)
    monkeypatch.setattr(mod, "my_role", lambda: "cio")
    mod._writes = writes
    return mod


def _msg(mid, frm="exec", sent="2026-12-12T15:00:00-08:00", typ="task"):
    return {
        "id": mid,
        "from": frm,
        "to": ["cio"],
        "cc": [],
        "type": typ,
        "requires_ack": typ in ("task", "canary"),
        "subject": f"subject {mid}",
        "sent_at": sent,
        "_path": f"messages/{mid}.md",
    }


def _ack(mail4, mid, unread_ok=None, note=None):
    return mail4.cmd_ack(
        types.SimpleNamespace(id=mid, state="done", note=note, as_role=None, unread_ok=unread_ok)
    )


def _start_list(mail4):
    Path(mail4.seen_path()).write_text(f"# start {START}\n")


def test_ack_of_an_unread_id_is_refused_and_writes_nothing(mail4, capsys):
    _start_list(mail4)
    assert _ack(mail4, "NEW") == 2
    err = capsys.readouterr().err
    assert "NEW" in err and "never printed" in err and "--unread-ok" in err
    assert mail4._writes == []


def test_read_then_ack_passes_without_override_text(mail4, capsys):
    _start_list(mail4)
    assert mail4.cmd_read(types.SimpleNamespace(id="NEW")) == 0
    assert _ack(mail4, "NEW") == 0
    [(path, text)] = mail4._writes
    assert path == "acks/cio.log"
    assert text.startswith("NEW ") and " done" in text and "acked unread" not in text


def test_override_acks_and_writes_the_reason_into_the_ack_line(mail4):
    _start_list(mail4)
    assert _ack(mail4, "NEW", unread_ok="handled in the v3 copy", note="replied") == 0
    [(_, text)] = mail4._writes
    assert "replied [acked unread: handled in the v3 copy]" in text


def test_empty_reason_is_no_override(mail4):
    _start_list(mail4)
    assert _ack(mail4, "NEW", unread_ok="   ") == 2
    assert mail4._writes == []


def test_mail_from_before_the_list_and_canaries_are_exempt(mail4):
    _start_list(mail4)
    assert _ack(mail4, "OLD") == 0
    assert _ack(mail4, "CAN") == 0
    assert all("acked unread" not in text for _, text in mail4._writes)


def test_no_seen_list_refuses(mail4):
    assert not Path(mail4.seen_path()).exists()
    assert _ack(mail4, "NEW") == 2
    assert mail4._writes == []


def test_override_reason_obeys_the_clock_rule(mail4):
    _start_list(mail4)
    assert _ack(mail4, "NEW", unread_ok="read it at 15:2x") == 2
    assert mail4._writes == []


# --- Piped reads (CIO 2026-12-13; Exec 01M9R9DVX6) ---
# A read whose stdout is a pipe is recorded `piped`; ack needs one print that wasn't. send
# --require-read still counts a piped print (unchanged). `read --body-only` drops the header.


def _read(mail4, mid, monkeypatch, piped, body_only=False):
    monkeypatch.setattr(mail4, "stdout_piped", lambda: piped)
    return mail4.cmd_read(types.SimpleNamespace(id=mid, body_only=body_only))


def test_piped_only_read_is_refused_naming_the_pipe(mail4, monkeypatch, capsys):
    _start_list(mail4)
    assert _read(mail4, "NEW", monkeypatch, piped=True) == 0
    assert (
        "NEW" in Path(mail4.seen_path()).read_text()
        and " piped" in Path(mail4.seen_path()).read_text()
    )
    assert _ack(mail4, "NEW") == 2
    err = capsys.readouterr().err
    assert "stdout was" in err and "--body-only" in err and "--unread-ok" in err
    assert mail4._writes == []


def test_the_refusal_names_the_measured_stdout_type(mail4, monkeypatch, capsys):
    """HOST 01M9RA4K66: say what stdout was, so a harness difference isn't read as unread mail."""
    _start_list(mail4)
    assert _read(mail4, "NEW", monkeypatch, piped="fifo") == 0
    assert "NEW" in Path(mail4.seen_path()).read_text().split(" piped fifo")[0]
    assert _ack(mail4, "NEW") == 2
    assert "stdout was fifo" in capsys.readouterr().err


def test_a_later_unpiped_read_clears_it(mail4, monkeypatch):
    _start_list(mail4)
    _read(mail4, "NEW", monkeypatch, piped=True)
    _read(mail4, "NEW", monkeypatch, piped=False)
    assert _ack(mail4, "NEW") == 0
    [(_, text)] = mail4._writes
    assert "acked unread" not in text


def test_piped_only_override_writes_the_reason(mail4, monkeypatch):
    _start_list(mail4)
    _read(mail4, "NEW", monkeypatch, piped=True)
    assert _ack(mail4, "NEW", unread_ok="message was 6 lines, head -8 kept it whole") == 0
    [(_, text)] = mail4._writes
    assert "[acked unread: message was 6 lines, head -8 kept it whole]" in text


def test_send_require_read_still_counts_a_piped_print(mail4, monkeypatch):
    _start_list(mail4)
    _read(mail4, "NEW", monkeypatch, piped=True)
    start, ids = mail4.seen_load()
    assert "NEW" in ids
    assert "NEW" not in mail4.seen_load(whole_only=True)[1]


def test_body_only_drops_the_header(mail4, monkeypatch, capsys):
    monkeypatch.setattr(mail4, "show", lambda tip, path: "---\nid: NEW\n---\nthe body\n")
    for m in mail4.all_messages("tip"):
        m["_body"] = "the body\n"
    capsys.readouterr()
    assert _read(mail4, "NEW", monkeypatch, piped=False, body_only=True) == 0
    out = capsys.readouterr().out
    assert "the body" in out and "id: NEW" not in out


def test_stdout_piped_is_false_without_a_real_fd(mail4, monkeypatch):
    import io as _io

    monkeypatch.setattr(mail4.sys, "stdout", _io.StringIO())
    assert mail4.stdout_piped() == ""


@pytest.mark.parametrize(
    "shell, piped",
    [("| cat", "fifo"), ("> /dev/null", "char-device"), ("> {f}", "")],
)
def test_stdout_piped_on_real_fds(tmp_path, shell, piped):
    import subprocess
    import sys as _sys

    probe = (
        "import importlib.util,sys;"
        f"s=importlib.util.spec_from_file_location('m', {str(ROOT / 'scripts' / 'mail4.py')!r});"
        "m=importlib.util.module_from_spec(s);s.loader.exec_module(m);"
        "sys.stderr.write(repr(m.stdout_piped()))"
    )
    cmd = f"{_sys.executable} -c \"{probe}\" {shell.format(f=tmp_path / 'out.txt')}"
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    assert r.stderr.strip().endswith(repr(piped)), r.stderr
