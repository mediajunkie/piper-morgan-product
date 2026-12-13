"""mail4.py, sprint 4 goal 6's first batch (https://github.com/mediajunkie/piper-morgan-product/issues/2649).

xian's 12-12 ruling (Exec 01M9P2TMBC); the proposal's sections 3 and 4.

Pinned here (item 1, read-before-send by default, is pinned in test_mail4_require_read.py):
- item 2, cite only what you've read: a cited mail id (body, subject or --in-reply-to; full, or
  its first 10 characters) must be one this worktree printed with `read`, one the sender sent, or
  one from before the seen list began. Otherwise NOT SENT, naming it; `--ignore-unread REASON`
  sends with the ids in the footer. An elided id (`01M9...`) is refused outright; an ambiguous
  prefix is refused; an id matching no message is left alone.
- item 11, ack on act: a send acks done, in the same commit, the mail its --in-reply-to names,
  if that mail was addressed to the sender, isn't acked and was printed whole here. A body or
  subject that only cites a mail never acks it (HOST 01M9RAS2XW). Not mail to others, not a
  piped-only print, not one already acked.
- item 12, only owed mail counts: `read` acks `read` a message that owes no ack, or reaches the
  role only as a cc, when it prints it whole. A task, decision request or ruling relay is never
  marked (cc or --no-ack alike); `inbox --show` marks nothing; a piped print marks nothing.
- item 11's --still-owed keeps the thread link and skips the ack; "01..." in ordinary text is not
  an elided id (Arch 01M9RC78S1, HOST 01M9RC8HPJ).
"""

import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
START = "2026-12-12T09:00:00-08:00"
LATER = "2026-12-12T15:00:00-08:00"


def _id(tag):
    # A ULID-shaped id: "01" + 24 Crockford characters; the tag makes the first 10 differ.
    return ("01M9" + tag + "0" * 26)[:26]


TASK = _id("TASK")  # exec -> cio, task, requires ack
FYI = _id("FY11")  # exec -> cio, fyi
CCT = _id("CCT1")  # exec -> arch, cc cio, task
OTH = _id("0TH1")  # exec -> arch only
MINE = _id("M1NE")  # cio -> exec
OLD = _id("0XD1")  # exec -> cio, before the list began
TWIN_A = "01M9TW1N00" + "A" * 16
TWIN_B = "01M9TW1N00" + "B" * 16


def _msg(mid, frm="exec", to=("cio",), cc=(), typ="task", sent=LATER):
    return {
        "id": mid,
        "from": frm,
        "to": list(to),
        "cc": list(cc),
        "type": typ,
        "requires_ack": typ in ("task", "decision-request"),
        "subject": f"subject {mid}",
        "sent_at": sent,
        "_path": f"messages/{mid}.md",
        "_body": f"body of {mid}\n",
    }


@pytest.fixture
def mail4(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_2649", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("PIPER_MAIL4_SEEN", str(tmp_path / "seen.log"))
    Path(tmp_path / "seen.log").write_text(f"# start {START}\n")
    msgs = [
        _msg(TASK),
        _msg(FYI, typ="fyi"),
        _msg(CCT, to=("arch",), cc=("cio",)),
        _msg(OTH, to=("arch",)),
        _msg(MINE, frm="cio", to=("exec",), typ="fyi"),
        _msg(OLD, sent="2026-12-12T08:00:00-08:00"),
        _msg(TWIN_A),
        _msg(TWIN_B),
    ]
    commits = []
    acked = {}

    def fake_commit(changes, message, attempts=6):
        commits.append({path: fn("") for path, fn in changes.items()})
        return "c0ffee" * 7

    monkeypatch.setattr(mod, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(mod, "all_messages", lambda tip: msgs)
    monkeypatch.setattr(mod, "show", lambda tip, path: f"---\nid: x\n---\n\nshown {path}\n")
    monkeypatch.setattr(mod, "acks", lambda tip, role: acked)
    monkeypatch.setattr(
        mod, "load_roles", lambda tip: {r: {"pilot": True} for r in ("cio", "exec", "arch")}
    )
    monkeypatch.setattr(mod, "commit", fake_commit)
    monkeypatch.setattr(mod, "my_role", lambda: "cio")
    monkeypatch.setattr(mod, "stdout_piped", lambda: False)
    mod._commits, mod._acked, mod._tmp = commits, acked, tmp_path
    return mod


def _read(mail4, mid, piped=False):
    mail4.stdout_piped = lambda: piped
    rc = mail4.cmd_read(types.SimpleNamespace(id=mid, body_only=False))
    mail4.stdout_piped = lambda: False
    return rc


def _send(mail4, body, *extra, subject="s"):
    f = mail4._tmp / "body.md"
    f.write_text("reply-to: x\n\n" + body + "\n")
    a = mail4.build_parser().parse_args(
        ["send", "--as", "cio", "--to", "exec", "--type", "fyi", "--subject", subject]
        + ["--body-file", str(f), *extra]
    )
    return mail4.cmd_send(a)


def _read_all_owed(mail4):
    # Item 1: anything to cio since the start must be read before cio can send at all.
    for mid in (TASK, FYI, CCT, TWIN_A, TWIN_B):
        _read(mail4, mid)
    mail4._commits.clear()


def _sent_text(mail4):
    [c] = [c for c in mail4._commits if any(p.startswith("messages/") for p in c)]
    return next(t for p, t in c.items() if p.startswith("messages/")), c


# --- item 2 ---


def test_citing_mail_not_read_here_is_refused_naming_it(mail4, capsys):
    _read_all_owed(mail4)
    assert _send(mail4, f"per {OTH[:10]}, done") == 2
    err = capsys.readouterr().err
    assert OTH in err and "never printed" in err and "NOT SENT, cites 1 unread" in err
    assert mail4._commits == []


def test_citing_read_own_and_old_mail_passes(mail4):
    _read_all_owed(mail4)
    assert _send(mail4, f"re {TASK[:10]}, {MINE}, {OLD[:10]}") == 0


def test_a_short_prefix_and_an_unknown_id_are_left_alone(mail4):
    _read_all_owed(mail4)
    assert _send(mail4, f"see {OTH[:8]} and {_id('ZZZZ')}") == 0


def test_in_reply_to_and_subject_are_checked_too(mail4):
    _read_all_owed(mail4)
    assert _send(mail4, "ok", "--in-reply-to", OTH) == 2
    assert _send(mail4, "ok", subject=f"Re: {OTH[:10]}") == 2


def test_override_footers_the_cited_unread_ids(mail4):
    _read_all_owed(mail4)
    assert _send(mail4, f"per {OTH[:10]}", "--ignore-unread", "read on GitHub") == 0
    text, _ = _sent_text(mail4)
    assert f"Cites mail not read here ({OTH}); reason: read on GitHub" in text


def test_item_1s_footer_is_not_read_as_citations(mail4):
    """Exec 01M9REJN46 (Web's 01M9REB73Y): the unread-mail footer listed every unread id, and item 2
    then read those ids as citations, so the second footer repeated the first."""
    assert _send(mail4, "a note citing nothing", "--ignore-unread", "draining later") == 0
    text, _ = _sent_text(mail4)
    assert "Sent with unread mail (" in text and TASK in text
    assert "Cites mail not read here" not in text


@pytest.mark.parametrize("text", ["from 2026-12-01... to 12-13", "rows 01… and 02…", "x 01... y"])
def test_ordinary_text_with_01_and_an_ellipsis_is_not_an_elided_id(mail4, text):
    """Arch 01M9RC78S1: "01..." needs two id characters before it counts."""
    _read_all_owed(mail4)
    assert _send(mail4, text) == 0


@pytest.mark.parametrize("cut", ["01M9...", "01M9TASK…", "01M9TASK00..."])
def test_an_elided_id_is_refused(mail4, capsys, cut):
    _read_all_owed(mail4)
    assert _send(mail4, f"per {cut}") == 2
    assert "elided" in capsys.readouterr().err


def test_an_ambiguous_prefix_is_refused(mail4, capsys):
    _read_all_owed(mail4)
    assert _send(mail4, "per 01M9TW1N00") == 2
    assert "more than one" in capsys.readouterr().err


# --- item 11 ---


def test_send_acks_the_mail_it_answers_in_the_same_commit(mail4, capsys):
    _read_all_owed(mail4)
    assert _send(mail4, "done", "--in-reply-to", TASK) == 0
    _, c = _sent_text(mail4)
    log = c["acks/cio.log"]
    assert log.startswith(f"{TASK} ") and " done [ack on act: " in log
    assert "acked on act" in capsys.readouterr().out


def test_a_cc_task_answered_is_acked_too(mail4):
    _read_all_owed(mail4)
    assert _send(mail4, "done", "--in-reply-to", CCT) == 0
    _, c = _sent_text(mail4)
    assert f"{CCT} " in c["acks/cio.log"]


def test_a_body_or_subject_citation_alone_never_acks(mail4):
    """HOST 01M9RAS2XW: 'asked in X' cites X; it hasn't done X."""
    _read_all_owed(mail4)
    assert _send(mail4, f"still waiting on {TASK[:10]}; see {CCT}", subject=f"re {TASK[:10]}") == 0
    _, c = _sent_text(mail4)
    assert "acks/cio.log" not in c


@pytest.mark.parametrize("case", ["to_others", "already_acked", "piped_only"])
def test_ack_on_act_skips_mail_to_others_already_acked_and_piped_only(mail4, tmp_path, case):
    _read_all_owed(mail4)
    _read(mail4, OTH)
    mail4._acked[CCT] = ["done"]
    p = Path(tmp_path / "seen.log")
    p.write_text(p.read_text().replace(f"{TASK} ", f"{TASK}-old "))  # TASK's whole print gone
    _read(mail4, TASK, piped=True)
    mail4._commits.clear()
    target = {"to_others": OTH, "already_acked": CCT, "piped_only": TASK}[case]
    assert _send(mail4, "answered", "--in-reply-to", target) == 0
    _, c = _sent_text(mail4)
    assert "acks/cio.log" not in c


# --- item 12 ---


def test_reading_an_fyi_marks_it_read(mail4):
    _read(mail4, FYI)
    [c] = mail4._commits
    assert (
        c["acks/cio.log"].startswith(f"{FYI} ") and "read [shown, no ack owed]" in c["acks/cio.log"]
    )


def test_a_task_is_never_marked_cc_or_no_ack_alike(mail4, monkeypatch):
    """Arch 01M9RC78S1, HOST 01M9RC8HPJ: a task leaves the inbox only by an ack."""
    noack = _msg(_id("N0AK"))
    noack["requires_ack"] = False  # a task sent with --no-ack
    mail4.all_messages("tip").append(noack)
    for mid in (CCT, TASK, noack["id"]):
        _read(mail4, mid)
    assert mail4._commits == []


def test_a_cc_fyi_that_asks_an_ack_is_marked(mail4):
    m = _msg(_id("CCF1"), to=("arch",), cc=("cio",), typ="fyi")
    m["requires_ack"] = True
    mail4.all_messages("tip").append(m)
    _read(mail4, m["id"])
    [c] = mail4._commits
    assert f"{m['id']} " in c["acks/cio.log"]


def test_a_piped_read_or_an_acked_one_or_someone_elses_marks_nothing(mail4):
    _read(mail4, FYI, piped=True)
    mail4._acked[FYI] = ["read"]
    _read(mail4, FYI)
    _read(mail4, OTH)
    assert mail4._commits == []


def test_inbox_show_marks_nothing(mail4, capsys):
    """Arch 01M9RC78S1: the longest print is the likeliest to be cut; only `read` marks."""
    a = types.SimpleNamespace(role=None, ids=False, show=True)
    mail4.canaried_today = lambda msgs, role: True
    assert mail4.cmd_inbox(a) == 0
    assert mail4._commits == []


def test_still_owed_keeps_the_thread_and_skips_the_ack(mail4, capsys):
    _read_all_owed(mail4)
    assert _send(mail4, "a question back", "--in-reply-to", TASK, "--still-owed") == 0
    text, c = _sent_text(mail4)
    assert "acks/cio.log" not in c and f"in_reply_to: {TASK}" in text
    assert "left unacked" in capsys.readouterr().out
