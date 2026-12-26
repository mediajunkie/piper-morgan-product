"""Issue 2833: the cohort's tools Python (bare python3 on Amber).

Covers what can run anywhere, with no network and no Homebrew: the requirements file's shape,
the shim's two paths, the verify path's refusal of an unbuilt env, and --install-shim's refusal
to replace a file that is not the shim. The build itself (pip from PyPI) is measured on Amber
when Pard runs --build; see the issue.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REQ = ROOT / "scripts" / "tools-python-requirements.txt"
ENSURE = ROOT / "scripts" / "ensure-tools-python.sh"
SHIM = ROOT / "scripts" / "tools-python3-shim.sh"


def _run(args, env_extra, cwd=ROOT):
    env = {**os.environ, **env_extra}
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=60)


def test_requirements_pin_every_package_and_name_its_import():
    text = REQ.read_text()
    assert re.search(r"^# python: 3\.\d+$", text, re.M)
    rows = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    assert rows, "no requirement rows"
    for ln in rows:
        assert re.match(
            r"^[A-Za-z0-9_.-]+==[\w.]+( --hash=sha256:[0-9a-f]{64})+\s+# import: [A-Za-z_]\w*$", ln
        ), ln  # issue 2834: every row carries at least one file hash
    imports = [ln.rsplit("# import: ", 1)[1] for ln in rows]
    assert "yaml" in imports  # mail4.py's need, the reason this exists


def test_build_installs_with_require_hashes():
    # Issue 2834: a file changed on PyPI under the same version must fail the build.
    text = ENSURE.read_text()
    installs = [ln for ln in text.splitlines() if 'pip" install' in ln]
    assert installs, "no pip install line in the ensure script"
    for ln in installs:
        assert "--require-hashes" in ln, ln


def test_shim_runs_the_named_tools_python():
    r = _run(
        ["sh", str(SHIM), "-c", "import sys; print(sys.executable)"],
        {"PIPER_TOOLS_PYTHON": sys.executable},
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == sys.executable
    assert r.stderr == ""


def test_shim_says_so_when_the_venv_is_missing(tmp_path):
    r = _run(
        ["sh", str(SHIM), "-c", "pass"],
        {"PIPER_TOOLS_PYTHON": str(tmp_path / "absent" / "python3")},
    )
    assert "the tools venv is missing" in r.stderr
    assert "ensure-tools-python.sh --build" in r.stderr


def test_verify_refuses_an_env_that_was_never_built(tmp_path):
    r = _run(["bash", str(ENSURE)], {"XDG_CACHE_HOME": str(tmp_path)})
    assert r.returncode == 1
    assert r.stdout == ""
    assert "--build" in r.stderr


def test_install_shim_writes_the_shim_and_refuses_a_foreign_file(tmp_path):
    dst = tmp_path / "bin" / "python3"
    r = _run(["bash", str(ENSURE), "--install-shim"], {"PIPER_TOOLS_SHIM_PATH": str(dst)})
    assert r.returncode == 0, r.stderr
    assert dst.read_text() == SHIM.read_text()
    assert os.access(dst, os.X_OK)
    again = _run(["bash", str(ENSURE), "--install-shim"], {"PIPER_TOOLS_SHIM_PATH": str(dst)})
    assert again.returncode == 0, again.stderr  # replacing our own shim is allowed

    foreign = tmp_path / "bin" / "other"
    foreign.write_text("#!/bin/sh\necho mine\n")
    r = _run(["bash", str(ENSURE), "--install-shim"], {"PIPER_TOOLS_SHIM_PATH": str(foreign)})
    assert r.returncode == 1
    assert "not the shim" in r.stderr
    assert foreign.read_text() == "#!/bin/sh\necho mine\n"


def test_unknown_flag_is_a_usage_error():
    r = _run(["bash", str(ENSURE), "--bogus"], {})
    assert r.returncode == 2
    assert "usage:" in r.stderr


def test_only_python3_is_run_from_the_tools_venv():
    """2848: --build moves the venv out of a staging folder, so its console scripts and
    bin/activate name a path that no longer exists. Every caller in scripts/, and the owner's
    read in tools-python.md, runs the venv's bin/python3 (pip as `python3 -m pip`)."""
    doc = ROOT / "docs" / "internal" / "operations" / "tools-python.md"
    files = [
        doc,
        *sorted((ROOT / "scripts").rglob("*")),
        *sorted((ROOT / ".claude" / "hooks").rglob("*")),
    ]
    entry = re.compile(r"(?:tools-python|tools-py[0-9.]+-[0-9a-f]+)/bin/([A-Za-z0-9_.-]+)")
    bad = []
    for f in files:
        if not f.is_file():
            continue
        try:
            text = f.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for name in entry.findall(text):
            if name != "python3":
                bad.append(f"{f.relative_to(ROOT)}: bin/{name}")
    assert not bad, bad
    assert "tools-python/bin/python3 -m pip freeze" in doc.read_text()
