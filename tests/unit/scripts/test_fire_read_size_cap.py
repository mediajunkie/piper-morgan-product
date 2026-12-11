"""fire-read-size-cap.py (2606): over fails, far under fails until lowered, missing is exit 3."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "fire-read-size-cap.py"


def load():
    spec = importlib.util.spec_from_file_location("fire_read_size_cap", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_bounds(tmp_path):
    m = load()
    (tmp_path / "a.md").write_bytes(b"x" * 1000)
    assert m.check(tmp_path, {"a.md": 1000}, slack=100)[0] == 0
    assert m.check(tmp_path, {"a.md": 1050}, slack=100)[0] == 0, "within slack passes"
    rc, out = m.check(tmp_path, {"a.md": 999}, slack=100)
    assert rc == 1 and out[0].startswith("OVER")
    rc, out = m.check(tmp_path, {"a.md": 1200}, slack=100)
    assert rc == 1 and out[0].startswith("LOWER") and "to 1000" in out[0]
    rc, out = m.check(tmp_path, {"gone.md": 10}, slack=100)
    assert rc == 3 and out[0].startswith("MISSING")


def test_repo_is_within_its_ceilings():
    m = load()
    rc, out = m.check()
    assert rc == 0, "\n".join(out)
