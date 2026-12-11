"""2577: the rollback guard refuses across a migration or behind a forward-only point.

LAYER: real git. The refusals run against a throwaway repository built in a temp directory; the
forward-only file's own check (Arch, 12-11) runs against this repository's history.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.rollback_guard import (
    FORWARD_ONLY,
    ROOT,
    Refused,
    check,
    forward_only_points,
    is_ancestor,
    main,
)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, path: str, text: str) -> str:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _git(repo, "add", path)
    _git(repo, "commit", "-q", "-m", path)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def history(tmp_path):
    """a -- b (app change) -- c (forward-only point) -- d (migration) -- e (app change)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@test.invalid")
    _git(repo, "config", "user.name", "t")
    shas = {
        "a": _commit(repo, "app.py", "1"),
        "b": _commit(repo, "app.py", "2"),
        "c": _commit(repo, "app.py", "3"),
        "d": _commit(repo, "alembic/versions/x.py", "migration"),
        "e": _commit(repo, "app.py", "4"),
    }
    points = tmp_path / "forward-only.txt"
    points.write_text(f"# comment\n\n{shas['c']} 2621 the point\n")
    return repo, shas, points


def test_a_rollback_with_the_same_schema_after_the_point_passes(history):
    repo, s, points = history
    assert check(s["d"], s["e"], cwd=repo, points_file=points).startswith("OK")


def test_a_rollback_across_a_migration_is_refused(history):
    repo, s, points = history
    with pytest.raises(Refused, match="alembic/ differ.*hand step"):
        check(s["c"], s["e"], cwd=repo, points_file=points)


def test_a_rollback_behind_a_forward_only_point_is_refused(history):
    repo, s, points = history
    with pytest.raises(Refused, match="forward-only point.*roll forward"):
        check(s["b"], s["c"], cwd=repo, points_file=points)


def test_a_malformed_sha_or_unknown_commit_is_refused(history):
    repo, s, points = history
    with pytest.raises(Refused, match="40 lowercase hex"):
        check(s["e"][:12], s["e"], cwd=repo, points_file=points)
    with pytest.raises(Refused, match="not a commit"):
        check("0" * 40, s["e"], cwd=repo, points_file=points)


def test_a_malformed_forward_only_line_fails_loudly(tmp_path):
    bad = tmp_path / "f.txt"
    bad.write_text("e671f71b4f 2621 short sha\n")
    with pytest.raises(ValueError, match="line 1"):
        forward_only_points(bad)


def test_the_cli_prints_one_line_and_exits_by_verdict(history, capsys, monkeypatch):
    import scripts.rollback_guard as guard

    repo, s, points = history
    monkeypatch.setattr(guard, "ROOT", repo)
    monkeypatch.setattr(guard, "FORWARD_ONLY", points)
    monkeypatch.setattr(guard, "check", lambda t, v: check(t, v, cwd=repo, points_file=points))
    assert main(["--target", s["b"], "--served", s["e"]]) == 1
    assert capsys.readouterr().out.startswith("REFUSED: ")


def test_the_real_forward_only_file_is_valid_and_every_point_is_on_main():
    """Arch: a typo in a sha must fail CI, not quietly let a rollback through.

    Tests and coverage check out full history, so this runs where it gates. Two scheduled
    workflows (dependency-health, monthly housekeeping) check out one commit, where no ancestry can
    be read; only there does it skip, and it says so.
    """
    shallow = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    if shallow == "true":
        pytest.skip("shallow checkout: ancestry cannot be read (Tests and coverage run full depth)")
    points = forward_only_points(FORWARD_ONLY)
    assert points, "ops/forward-only.txt has no points (2621's is the first)"
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    for sha, issue, why in points:
        assert int(issue) > 0 and why.strip(), sha
        assert is_ancestor(sha, head), f"{sha} is not an ancestor of this checkout's HEAD"


def test_removing_a_point_without_its_trailer_is_caught(history):
    from scripts.rollback_guard import unexplained_removals

    repo, s, _ = history
    rel = "ops/forward-only.txt"
    _commit(repo, rel, f"{s['c']} 2621 the point\n{s['b']} 9 another\n")
    assert unexplained_removals(cwd=repo, rel=rel) == []
    _commit(repo, rel, f"{s['c']} 2621 the point\n")  # removes s['b'] with no trailer
    assert unexplained_removals(cwd=repo, rel=rel) == [
        f"{_git(repo, 'rev-parse', 'HEAD')[:10]} removed {s['b'][:10]}"
    ]
    (repo / rel).write_text("")
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", f"drop it\n\nforward-only-removed: {s['c']} mailed HOST, Arch")
    assert len(unexplained_removals(cwd=repo, rel=rel)) == 1  # the earlier one is still unexplained


def test_no_forward_only_point_on_main_was_removed_without_its_trailer():
    """HOST and Arch (12-11): the file only grows unless a removal carries its trailer."""
    from scripts.rollback_guard import unexplained_removals

    shallow = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    if shallow == "true":
        pytest.skip("shallow checkout: history cannot be read (Tests and coverage run full depth)")
    assert unexplained_removals() == []


D = "sha256:" + "a" * 64


@pytest.mark.parametrize(
    "releases,expected",
    [
        (
            [
                {
                    "Version": 41,
                    "Status": "complete",
                    "ImageRef": f"registry.fly.io/piper-morgan@{D}",
                }
            ],
            True,
        ),
        ([{"version": 41, "status": "succeeded", "image": {"ref": f"x@{D}"}}], True),
        ([{"Version": 41, "Status": "failed", "ImageRef": f"x@{D}"}], False),  # tried, not served
        ([{"Version": 41, "Status": "complete", "ImageRef": "x@sha256:" + "b" * 64}], False),
        ([{"Version": 41, "ImageRef": f"x@{D}"}], False),  # no status: not proven
        ({"not": "a list"}, False),
        ([], False),
    ],
)
def test_rule_a_needs_a_finished_release_of_that_image(releases, expected):
    from scripts.rollback_guard import served_in_release_history

    assert served_in_release_history(releases, f"registry.fly.io/piper-morgan@{D}") is expected


def test_rule_a_cli_refuses_an_image_no_finished_release_ran(tmp_path, capsys):
    import json

    f = tmp_path / "rel.json"
    f.write_text(json.dumps([{"Status": "failed", "ImageRef": f"x@{D}"}]))
    assert main(["--releases-json", str(f), "--digest", f"x@{D}"]) == 1
    assert "never served" in capsys.readouterr().out
