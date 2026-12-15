"""issue-say.py: the checked route for issue comments and closes (root-cause proposal item 8, CIO 12-14).

Pinned: a body with an elided mail id, an estimated minute, or git state that isn't so is refused
and gh is never called; --git-unchecked REASON posts with a footer; a clean body posts once with the
right gh command; close without a body closes; --evidence warns, never refuses.
"""

import importlib.util
import subprocess
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def say(tmp_path):
    spec = importlib.util.spec_from_file_location("issue_say", ROOT / "scripts" / "issue-say.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.UNSERVED_LIST = tmp_path / "no-such-list.txt"  # never the machine's real list
    return mod


@pytest.fixture
def m4(say, monkeypatch):
    m = say.load_mail4()
    monkeypatch.setattr(m, "git_state_problems", lambda text: ([], []))
    return m


class Gh:
    def __init__(self, rc=0):
        self.calls, self.rc, self.bodies = [], rc, []

    def __call__(self, cmd):
        self.calls.append(cmd)
        if "--body-file" in cmd:
            self.bodies.append(Path(cmd[cmd.index("--body-file") + 1]).read_text())
        return types.SimpleNamespace(returncode=self.rc)


def body(tmp_path, text):
    f = tmp_path / "b.md"
    f.write_text(text)
    return str(f)


def test_a_clean_comment_posts_once(say, m4, tmp_path):
    gh = Gh()
    assert (
        say.main(["comment", "2660", "--body-file", body(tmp_path, "Served on beta.\n")], gh, m4)
        == 0
    )
    assert gh.calls[0][:4] == ["gh", "issue", "comment", "2660"] and "--repo" in gh.calls[0]
    assert gh.bodies == ["Served on beta.\n"]


@pytest.mark.parametrize(
    "text,word",
    [
        ("Per 01M9VH2WHW… this is done.", "elided mail id"),
        ("Deployed at ~14:3x today.", "clock rule"),
    ],
)
def test_refused_bodies_never_reach_gh(say, m4, tmp_path, capsys, text, word):
    gh = Gh()
    assert say.main(["comment", "1", "--body-file", body(tmp_path, text)], gh, m4) == 2
    assert gh.calls == [] and word in capsys.readouterr().err


def test_git_state_refuses_unless_unchecked_with_a_reason(say, m4, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        m4, "git_state_problems", lambda text: (["no repo here has commit deadbeef12"], [])
    )
    gh = Gh()
    f = body(tmp_path, "Fixed in deadbeef12.\n")
    assert say.main(["comment", "1", "--body-file", f], gh, m4) == 2 and gh.calls == []
    assert "NOT POSTED (git-state check)" in capsys.readouterr().err
    assert say.main(["comment", "1", "--body-file", f, "--git-unchecked", " "], gh, m4) == 2
    assert (
        say.main(
            ["comment", "1", "--body-file", f, "--git-unchecked", "in the website repo"], gh, m4
        )
        == 0
    )
    assert (
        "Git state not confirmed here (no repo here has commit deadbeef12); reason: in the website repo"
        in gh.bodies[0]
    )


def test_close_with_and_without_a_body(say, m4, tmp_path):
    gh = Gh()
    assert say.main(["close", "7", "--reason", "completed"], gh, m4) == 0
    assert gh.calls[0][:4] == ["gh", "issue", "close", "7"] and gh.calls[0][-2:] == [
        "--reason",
        "completed",
    ]
    assert (
        say.main(["close", "8", "--body-file", body(tmp_path, "Done: 3 of 3 rows.\n")], gh, m4) == 0
    )
    # Arch 01M9VKW5R7: the note goes as a comment from the file, then a bare close.
    assert [c[:4] for c in gh.calls[1:]] == [
        ["gh", "issue", "comment", "8"],
        ["gh", "issue", "close", "8"],
    ]
    assert gh.bodies == ["Done: 3 of 3 rows.\n"] and "--comment" not in gh.calls[2]


def test_a_failed_comment_stops_the_close(say, m4, tmp_path):
    gh = Gh(rc=1)
    assert say.main(["close", "9", "--body-file", body(tmp_path, "note\n")], gh, m4) == 1
    assert len(gh.calls) == 1


def test_the_temp_file_is_removed_when_gh_is_missing(say, m4, tmp_path, monkeypatch):
    made = []
    real = say.tempfile.NamedTemporaryFile

    def tracking(*a, **k):
        f = real(*a, **k)
        made.append(f.name)
        return f

    monkeypatch.setattr(say.tempfile, "NamedTemporaryFile", tracking)

    def no_gh(cmd):
        raise FileNotFoundError("gh")

    with pytest.raises(FileNotFoundError):
        say.main(["comment", "1", "--body-file", body(tmp_path, "ok\n")], no_gh, m4)
    assert made and not Path(made[0]).exists()


def test_comment_needs_a_body_and_dry_run_posts_nothing(say, m4, tmp_path):
    gh = Gh()
    assert say.main(["comment", "1"], gh, m4) == 2
    assert (
        say.main(["comment", "1", "--body-file", body(tmp_path, "ok\n"), "--dry-run"], gh, m4) == 0
    )
    assert gh.calls == []


def test_evidence_warns_and_still_posts(say, m4, tmp_path, capsys):
    ev = tmp_path / "ev.txt"
    ev.write_text("passed: 581\n")
    gh = Gh()
    f = body(tmp_path, "581 passed and 26 skipped.\n")
    assert say.main(["comment", "1", "--body-file", f, "--evidence", str(ev)], gh, m4) == 0
    err = capsys.readouterr().err
    assert "1 found in no evidence file: 26" in err and len(gh.calls) == 1


def test_a_gh_failure_is_exit_1(say, m4, tmp_path):
    assert say.main(["comment", "1", "--body-file", body(tmp_path, "ok\n")], Gh(rc=1), m4) == 1


def test_a_credential_shape_is_refused_and_never_echoed(say, m4, tmp_path, capsys):
    """HOST 01M9VKCJ99: the issue surface gets the check mail-send already has."""
    key = "ghp_" + "Ab3" * 10
    gh = Gh()
    assert (
        say.main(["comment", "1", "--body-file", body(tmp_path, f"token {key} works\n")], gh, m4)
        == 2
    )
    err = capsys.readouterr().err
    assert gh.calls == [] and "credential-shaped" in err and "ghp_…3Ab3" in err and key not in err


def test_a_masked_form_and_a_lowercase_name_pass(say, m4, tmp_path):
    gh = Gh()
    f = body(tmp_path, "the key ghp_…WXYZ was rotated; sk-learning-rate-schedule-name is a name\n")
    assert say.main(["comment", "1", "--body-file", f], gh, m4) == 0


@pytest.fixture
def listed(say, tmp_path):
    f = tmp_path / "unserved.txt"
    f.write_text("2632\n\n77\n")
    say.UNSERVED_LIST = f
    return f


@pytest.mark.parametrize(
    "argv", [["comment", "2632", "--body-file"], ["close", "2632", "--body-file"]]
)
def test_a_listed_issue_is_refused_without_served(say, m4, tmp_path, listed, capsys, argv):
    """HOST 01M9VMWAR0: comment or close on an unserved security issue is refused."""
    gh = Gh()
    assert say.main(argv + [body(tmp_path, "the path is /x\n")], gh, m4) == 2
    err = capsys.readouterr().err
    assert gh.calls == [] and "hard rule 9" in err and "/x" not in err and "/health git_sha" in err


def test_a_bare_close_on_a_listed_issue_is_refused(say, m4, listed):
    gh = Gh()
    assert say.main(["close", "77"], gh, m4) == 2 and gh.calls == []


def test_served_on_main_posts_with_a_footer(say, m4, tmp_path, listed, monkeypatch):
    monkeypatch.setattr(say, "served_on_main", lambda sha: (True, "4f534a45cc" + "0" * 30))
    gh = Gh()
    f = body(tmp_path, "Fixed; account follows.\n")
    assert say.main(["comment", "2632", "--body-file", f, "--served", "4f534a45cc"], gh, m4) == 0
    assert gh.bodies[0].endswith("Served at `4f534a45cc`.\n")


def test_served_not_on_main_is_refused(say, m4, tmp_path, listed, monkeypatch):
    monkeypatch.setattr(
        say, "served_on_main", lambda sha: (False, f"{sha} is not on origin/main here")
    )
    gh = Gh()
    f = body(tmp_path, "ok\n")
    assert say.main(["comment", "2632", "--body-file", f, "--served", "abc1234567"], gh, m4) == 2
    assert gh.calls == []


def test_an_unlisted_issue_posts_and_a_missing_list_fails_open(say, m4, tmp_path, listed, capsys):
    gh = Gh()
    assert say.main(["comment", "12", "--body-file", body(tmp_path, "ok\n")], gh, m4) == 0
    say.UNSERVED_LIST = tmp_path / "gone.txt"
    assert say.main(["comment", "2632", "--body-file", body(tmp_path, "ok\n")], gh, m4) == 0
    assert "unserved-security list was not read" in capsys.readouterr().err
    assert not (tmp_path / "gone.txt").exists()


def test_served_on_main_reads_real_git(say):
    """The real check, against this clone's git: origin/main's tip passes; a made-up hash does not."""
    tip = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "origin/main"], capture_output=True, text=True
    ).stdout.strip()
    assert say.served_on_main(tip)[0] is True
    assert say.served_on_main(tip[:10])[0] is True
    assert say.served_on_main("0a1b2c3d4e")[0] is False


@pytest.mark.parametrize("bad", ["--all", "origin/main", "HEAD~1", "abc"])
def test_served_takes_only_a_hex_sha(say, bad):
    """Arch 01M9VNXSAE: a value that isn't a sha never reaches git as an option or a ref."""
    ok, why = say.served_on_main(bad)
    assert ok is False and "not a commit sha" in why
