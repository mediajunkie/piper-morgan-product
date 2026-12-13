"""tests-naming.py (2637): the test files naming a changed file, whatever folder they're in.

The two 12-11 misses are replayed: each changed path must select the test that was missed, and a
selector that looks only in the changed file's own folder (the habit that missed them) must not.
"""

import importlib.util
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[3]

HOOK_CASE = (
    "scripts/git-hooks/commit-msg",
    "tests/unit/scripts/test_commit_message_shapes_1934.py",
)
TEMPLATE_CASE = (
    "templates/standup.html",
    "tests/unit/services/standup/test_standup_page_meta_render_1576.py",
)


def load():
    spec = importlib.util.spec_from_file_location(
        "tests_naming", ROOT / "scripts" / "tests-naming.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def folder_only(changed):
    """The habit: run the tests under the mirror of the changed file's own folder."""
    mirror = ROOT / "tests" / "unit" / PurePosixPath(changed).parent
    if not mirror.is_dir():
        return []
    return sorted(str(p.relative_to(ROOT)) for p in mirror.rglob("test_*.py"))


def test_the_hook_case_selects_the_missed_test(monkeypatch):
    monkeypatch.chdir(ROOT)
    changed, missed = HOOK_CASE
    assert missed in load().naming([changed])
    assert missed not in folder_only(changed)


def test_the_template_case_selects_the_missed_test(monkeypatch):
    monkeypatch.chdir(ROOT)
    changed, missed = TEMPLATE_CASE
    assert missed in load().naming([changed])
    assert missed not in folder_only(changed)


def test_keys_are_basename_and_dotted_module():
    m = load()
    assert m.keys_for("services/domain/models.py") == ["models.py", "services.domain.models"]
    assert m.keys_for("templates/standup.html") == ["standup.html"]
    assert m.keys_for("services/__init__.py") == []
    assert m.keys_for("a/b.h") == []  # under 4 characters


def test_a_changed_test_names_itself_and_archive_is_never_searched(monkeypatch):
    monkeypatch.chdir(ROOT)
    m = load()
    me = "tests/unit/scripts/test_tests_naming.py"
    got = m.naming([me])
    assert me in got
    assert not any(f.startswith("tests/archive/") for f in m.naming(["templates/standup.html"]))
