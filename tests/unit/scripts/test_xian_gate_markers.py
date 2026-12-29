"""Tests for scripts/xian_gate_markers.py (12-29 audit R20; marker form from PPM 01MB1HAR8B)."""

import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("xgm", ROOT / "scripts/xian_gate_markers.py")
xgm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(xgm)

ID = "01MB1HAR8BYAQ6MNRJV4DT3SZV"


def make_store(tmp_path, ids):
    store = tmp_path / "store"
    (store / "messages/2026/12/29").mkdir(parents=True)
    for i in ids:
        (store / f"messages/2026/12/29/{i}.md").write_text("x")
    run = lambda *a: subprocess.run(["git", "-C", str(store), *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
    run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "m")
    run("update-ref", "refs/remotes/origin/main", "HEAD")
    return store


def run_main(tmp_path, plan_text, ids, capsys):
    plan = tmp_path / "plan.md"
    plan.write_text(plan_text)
    rc = xgm.main(["--plans", str(plan), "--store", str(make_store(tmp_path, ids))])
    return rc, capsys.readouterr().out


def test_no_markers_is_clear(tmp_path, capsys):
    rc, out = run_main(tmp_path, "| #2358 | build waits on xian's word |\n", [ID], capsys)
    assert rc == 0
    assert "0 open marker(s)" in out


def test_marker_with_known_id_is_open(tmp_path, capsys):
    rc, out = run_main(tmp_path, f"| #1 | 🔒 xian: ship it?, asked {ID} |\n", [ID], capsys)
    assert rc == 0
    assert "open     " in out and ID in out and "ship it?" in out


def test_marker_short_prefix_is_found(tmp_path, capsys):
    rc, out = run_main(tmp_path, "🔒 xian: go?, asked 01MB1HAR8B\n", [ID], capsys)
    assert rc == 0


def test_marker_without_asked_is_a_finding(tmp_path, capsys):
    rc, out = run_main(tmp_path, "| #1 | 🔒 xian: ship it? |\n", [ID], capsys)
    assert rc == 1
    assert "FINDING" in out and "no 'asked" in out


def test_unknown_id_is_a_finding(tmp_path, capsys):
    rc, out = run_main(tmp_path, "🔒 xian: go?, asked 01MZZZZZZZZZZZZZZZZZZZZZZZ\n", [ID], capsys)
    assert rc == 1
    assert "not in the mail store" in out


def test_unreadable_store_is_not_clear(tmp_path, capsys):
    plan = tmp_path / "plan.md"
    plan.write_text(f"🔒 xian: go?, asked {ID}\n")
    rc = xgm.main(["--plans", str(plan), "--store", str(tmp_path / "nowhere")])
    assert rc == 3
    assert "NOT checked" in capsys.readouterr().out


def test_missing_plan_is_not_measured(tmp_path, capsys):
    rc = xgm.main(["--plans", str(tmp_path / "absent.md")])
    assert rc == 3


def test_quoted_example_of_the_form_is_skipped(tmp_path, capsys):
    rc, out = run_main(tmp_path, "The form: `🔒 xian: <the ask>, asked <mail id>`.\n", [ID], capsys)
    assert rc == 0
    assert "0 open marker(s)" in out
