"""roster_name_check.py: the rule-8 commit check on salted hashes (issue 2599, CIO 2026-12-09).

Every name here is made up for the fixture (Quillon Vantwerp, zarqa.example). No real roster is
read: the check takes its hash file from --hashes / PIPER_ROSTER_HASHES, built here by --build.

Pinned:
- tokens (an address, a username) match alone; pairs match as two consecutive words; a first name
  matches only on a line with a context word, so ordinary prose with a common first name passes;
- the refusal names path:line and never the word; exit 1 refuses, 0 passes;
- PIPER_ROSTER_OVERRIDE commits and logs the reason with no word in it;
- no hash file is a printed "not checked", exit 0; a broken file is exit 3 (the caller lets it through);
- the hash file carries no plain name.
"""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "roster_name_check.py"

PLAIN = {
    "tokens": ["quillon.v@zarqa.example", "qvantwerp77"],
    "pairs": ["Quillon Vantwerp"],
    "context_first": ["quillon"],
}


@pytest.fixture
def rnc():
    spec = importlib.util.spec_from_file_location("roster_name_check", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def hashes(rnc, tmp_path):
    plain = tmp_path / "plain.json"
    plain.write_text(json.dumps(PLAIN))
    out = tmp_path / "hashes.json"
    rnc.build(plain, out)
    return out


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    for cmd in (
        ["git", "init", "-q"],
        ["git", "config", "user.email", "t@example.invalid"],
        ["git", "config", "user.name", "t"],
    ):
        subprocess.run(cmd, cwd=r, check=True)
    (r / "a.md").write_text("start\n")
    subprocess.run(["git", "add", "a.md"], cwd=r, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=r, check=True)
    return r


def stage(repo, text, name="a.md"):
    (repo / name).write_text("start\n" + text)
    subprocess.run(["git", "add", name], cwd=repo, check=True)


def run(repo, hashes, env_extra=None):
    import os

    env = {**os.environ, "PIPER_ROSTER_HASHES": str(hashes)}
    env.pop("PIPER_ROSTER_OVERRIDE", None)
    env.update(env_extra or {})
    return subprocess.run(
        ["python3", str(SCRIPT), "--staged"], cwd=repo, capture_output=True, text=True, env=env
    )


def test_hash_file_holds_no_plain_name(hashes):
    text = hashes.read_text().lower()
    for word in ("quillon", "vantwerp", "zarqa", "qvantwerp77"):
        assert word not in text
    assert oct(hashes.stat().st_mode & 0o777) == "0o600"


def test_line_rules(rnc, hashes):
    h = rnc.load(hashes)
    m = rnc.line_matches
    assert m("mail went to Quillon.V@zarqa.example today", h)
    assert m("account qvantwerp77 redeemed", h)
    assert m("Spoke with Quillon Vantwerp about it", h)
    assert m("the tester Quillon asked again", h)
    assert m("invited quillon on 12-05", h)
    assert not m("Quillon said the page was slow", h), "a first name without context passes"
    assert not m("an alpha tester asked again", h)
    assert not m("vantwerp alone is not a pair", h)


def test_refusal_names_line_never_the_word(repo, hashes):
    stage(repo, "fine line\nthe tester Quillon asked\n")
    r = run(repo, hashes)
    assert r.returncode == 1
    assert "a.md:3" in r.stderr
    assert "quillon" not in r.stderr.lower()


def test_clean_commit_passes(repo, hashes):
    stage(repo, "an alpha tester asked about the page\n")
    assert run(repo, hashes).returncode == 0


def test_override_logs_reason_without_the_word(repo, hashes):
    stage(repo, "Quillon Vantwerp\n")
    r = run(repo, hashes, {"PIPER_ROSTER_OVERRIDE": "fixture test"})
    assert r.returncode == 0
    log = (repo / ".git" / "piper-roster-override.log").read_text()
    assert "reason=fixture test" in log and "lines=1" in log
    assert "quillon" not in log.lower()


def test_missing_file_says_not_checked(repo, tmp_path):
    stage(repo, "Quillon Vantwerp\n")
    r = run(repo, tmp_path / "absent.json")
    assert r.returncode == 0 and "NOT checked" in r.stderr


def test_broken_file_is_exit_3(repo, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    stage(repo, "x\n")
    r = run(repo, bad)
    assert r.returncode == 3 and "could not run" in r.stderr


def test_deleted_lines_are_not_checked(repo, hashes):
    stage(repo, "Quillon Vantwerp\n")
    subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "x"], cwd=repo, check=True
    )
    (repo / "a.md").write_text("start\n")
    subprocess.run(["git", "add", "a.md"], cwd=repo, check=True)
    assert run(repo, hashes).returncode == 0


def test_against_ref_checks_what_paths_add(repo, hashes):
    """mail-send.sh's mode: lines PATHS add over a ref; a new file counts whole; deleted adds nothing."""
    (repo / "a.md").write_text("start\nthe tester Quillon wrote\n")
    (repo / "new.md").write_text("clean\nQuillon Vantwerp\n")
    import os

    env = {**os.environ, "PIPER_ROSTER_HASHES": str(hashes)}
    env.pop("PIPER_ROSTER_OVERRIDE", None)
    r = subprocess.run(
        ["python3", str(SCRIPT), "--against", "HEAD", "a.md", "new.md", "gone.md"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 1
    assert "a.md:2" in r.stderr and "new.md:2" in r.stderr
    assert "quillon" not in r.stderr.lower()


def test_context_rule_is_local(rnc, hashes):
    """HOST 12-10: a first name counts only within the window of a context word."""
    h = rnc.load(hashes)
    far = "the tester asked " + "word " * 20 + "and quillon replied"
    assert not rnc.line_matches(far, h)
    assert rnc.line_matches("word " * 20 + "the tester quillon replied", h)


def test_only_new_matches_stop(repo, hashes):
    """Docs 12-10: a regenerated line that keeps an old match passes; a new match still stops."""
    stage(repo, '{"rows": ["the tester Quillon asked"]}\n')
    subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "old"], cwd=repo, check=True
    )
    (repo / "a.md").write_text('start\n{"rows": ["the tester Quillon asked", "a new row"]}\n')
    subprocess.run(["git", "add", "a.md"], cwd=repo, check=True)
    assert run(repo, hashes).returncode == 0, "the old match re-added by regeneration passes"
    (repo / "a.md").write_text(
        'start\n{"rows": ["the tester Quillon asked", "mail qvantwerp77 now"]}\n'
    )
    subprocess.run(["git", "add", "a.md"], cwd=repo, check=True)
    r = run(repo, hashes)
    assert r.returncode == 1 and "a.md:2" in r.stderr, "a new listed token on the same line stops"


def test_default_name_is_under_the_secret_deny(repo, hashes, tmp_path):
    """12-11 rename (HOST 01M9K4T8C5): the default name sits under the fleet's *secret* Read deny,
    and the old name is no longer read (the transitional fallback came out after HOST's mv)."""
    import os
    import shutil

    home = tmp_path / "home"
    shared = home / ".piper-shared"
    shared.mkdir(parents=True)
    stage(repo, "the tester Quillon asked\n")

    def run_default():
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("PIPER_ROSTER_HASHES", "PIPER_ROSTER_OVERRIDE")
        }
        env["HOME"] = str(home)
        return subprocess.run(
            ["python3", str(SCRIPT), "--staged"], cwd=repo, capture_output=True, text=True, env=env
        )

    shutil.copy(hashes, shared / "roster-name-hashes.json")
    r = run_default()
    assert r.returncode == 0 and "NOT checked" in r.stderr, "old name alone is not read"

    shutil.copy(hashes, shared / "roster-name-hashes-secret.json")
    assert run_default().returncode == 1, "the secret name is the default and refuses"


def stage_new_file(repo, name, text="plain text\n"):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text)
    subprocess.run(["git", "add", name], cwd=repo, check=True)


def test_new_file_name_with_a_pair_is_refused_without_the_word(repo, hashes):
    stage_new_file(repo, "docs/quillon-vantwerp-notes.md")
    r = run(repo, hashes)
    assert r.returncode == 1
    assert "a new file's NAME, number 1 in folder docs/" in r.stderr
    assert "quillon" not in r.stderr.lower()
    assert "vantwerp" not in r.stderr.lower()


def test_new_file_name_with_a_first_name_beside_a_context_word_is_refused(repo, hashes):
    stage_new_file(repo, "profiles/alpha-tester-profile-quillon-v.md")
    assert run(repo, hashes).returncode == 1


def test_new_file_name_with_a_username_is_refused(repo, hashes):
    stage_new_file(repo, "notes-qvantwerp77.md")
    assert run(repo, hashes).returncode == 1


def test_clean_new_file_name_passes(repo, hashes):
    stage_new_file(repo, "docs/alpha-tester-profile-template.md")
    assert run(repo, hashes).returncode == 0


def test_first_name_alone_in_a_file_name_passes(repo, hashes):
    stage_new_file(repo, "docs/quillon-notes.md")
    assert run(repo, hashes).returncode == 0


def test_rename_into_a_name_is_refused_and_out_of_one_passes(repo, hashes):
    stage_new_file(repo, "docs/plain.md", "x\n")
    subprocess.run(["git", "commit", "-q", "-m", "p"], cwd=repo, check=True)
    subprocess.run(["git", "mv", "docs/plain.md", "docs/quillon-vantwerp.md"], cwd=repo, check=True)
    assert run(repo, hashes).returncode == 1
    subprocess.run(["git", "commit", "-q", "--no-verify", "-m", "m"], cwd=repo, check=True)
    subprocess.run(["git", "mv", "docs/quillon-vantwerp.md", "docs/other.md"], cwd=repo, check=True)
    assert run(repo, hashes).returncode == 0


def test_an_edit_to_an_already_named_file_is_not_a_new_name(repo, hashes):
    stage_new_file(repo, "docs/quillon-vantwerp.md", "x\n")
    subprocess.run(["git", "commit", "-q", "--no-verify", "-m", "m"], cwd=repo, check=True)
    (repo / "docs/quillon-vantwerp.md").write_text("x\ny\n")
    subprocess.run(["git", "add", "docs/quillon-vantwerp.md"], cwd=repo, check=True)
    assert run(repo, hashes).returncode == 0


def test_file_name_check_with_override_logs_and_passes(repo, hashes):
    stage_new_file(repo, "docs/quillon-vantwerp-notes.md")
    r = run(repo, hashes, {"PIPER_ROSTER_OVERRIDE": "fixture"})
    assert r.returncode == 0


def test_against_ref_checks_new_path_names(repo, hashes):
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs/quillon-vantwerp.md").write_text("x\n")
    import os

    env = {**os.environ, "PIPER_ROSTER_HASHES": str(hashes)}
    env.pop("PIPER_ROSTER_OVERRIDE", None)
    r = subprocess.run(
        ["python3", str(SCRIPT), "--against", "HEAD", "docs/quillon-vantwerp.md"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 1


def test_refusal_never_prints_a_folder_named_for_the_person(repo, hashes):
    stage_new_file(repo, "docs/people/quillon-vantwerp/notes.md")
    r = run(repo, hashes)
    assert r.returncode == 1
    assert "quillon" not in r.stderr.lower()
    assert "vantwerp" not in r.stderr.lower()
    assert "folder docs/people/" in r.stderr


def test_non_ascii_path_is_read_as_itself(repo, hashes):
    stage_new_file(repo, "docs/qvantwerp77-é.md")
    assert run(repo, hashes).returncode == 1


def test_add_puts_one_hash_in_and_prints_no_term(rnc, hashes, tmp_path, capsys):
    """2063: a term from a private file joins the list; the output holds counts only."""
    term = tmp_path / "term.txt"
    term.write_text("Zorbaxia\n")
    before = json.loads(hashes.read_text())
    rnc.add_term(term, hashes, "tokens")
    out = capsys.readouterr().out.lower()
    assert "zorbaxia" not in out
    after = json.loads(hashes.read_text())
    assert len(after["tokens"]) == len(before["tokens"]) + 1
    assert after["salt"] == before["salt"] and after["pairs"] == before["pairs"]
    assert "zorbaxia" not in hashes.read_text().lower()
    assert oct(hashes.stat().st_mode & 0o777) == "0o600"
    h = rnc.load(hashes)
    assert rnc.line_matches("the Zorbaxia deck", h)
    assert rnc.line_matches("an old entry still matches: qvantwerp77", h)
    assert not rnc.line_matches("an ordinary line", h)


def test_add_refuses_a_bad_term_and_changes_nothing(rnc, hashes, tmp_path):
    term = tmp_path / "term.txt"
    before = hashes.read_text()
    term.write_text("\n")
    with pytest.raises(ValueError):
        rnc.add_term(term, hashes, "tokens")
    term.write_text("two words\n")
    with pytest.raises(ValueError):
        rnc.add_term(term, hashes, "tokens")
    assert hashes.read_text() == before


@pytest.mark.parametrize(
    "term,kind",
    [
        ("o'brien", "tokens"),
        ("zorb axia", "tokens"),
        ("zorbaxia-", "tokens"),
        ("zorb 9x", "pairs"),
    ],
)
def test_add_refuses_a_term_the_check_can_never_match(rnc, hashes, tmp_path, term, kind):
    """Arch 01MAD3HFW6: no digest that no line could ever produce; the file is unchanged."""
    f = tmp_path / "term.txt"
    f.write_text(term + "\n")
    before = hashes.read_text()
    with pytest.raises(ValueError):
        rnc.add_term(f, hashes, kind)
    assert hashes.read_text() == before


@pytest.mark.parametrize("term", ["zorbaxia", "zorba-xia", "zorba_xia2", "zorbaxia99"])
def test_add_accepts_a_term_the_check_can_match_and_it_fires(rnc, hashes, tmp_path, term):
    f = tmp_path / "term.txt"
    f.write_text(term + "\n")
    rnc.add_term(f, hashes, "tokens")
    assert rnc.line_matches(f"the {term} deck", rnc.load(hashes))
