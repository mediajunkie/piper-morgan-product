"""guard-heredoc-backticks: an unquoted heredoc with a backtick in its body is refused (2026-12-04).

Pard wrote a memo through ``cat <<EOF``. A backticked ``limactl ... delete`` in the prose ran as a
command and deleted a VM (HOST 01M918XPR9). The guard refuses that shape and nothing else:
quoted delimiters, escaped backticks, ``$(...)`` and here-strings pass.
"""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / ".claude" / "hooks" / "guard-heredoc-backticks.sh"
TICK = "`"


def run(command: str) -> subprocess.CompletedProcess:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run(
        ["bash", str(HOOK)], input=payload, capture_output=True, text=True, cwd=ROOT
    )


REFUSED = {
    "pard's memo": (
        "cat > memo.md <<EOF\nAfter run 4b, please run "
        f"{TICK}limactl stop piper-clean && limactl delete piper-clean{TICK}.\nEOF"
    ),
    "dash form": f"cat <<-END\n\tsee {TICK}ls{TICK}\n\tEND",
    "second heredoc on the line": (
        f"cat <<'A' >x; cat <<B >y\nsafe {TICK}one{TICK}\nA\nrun {TICK}two{TICK}\nB"
    ),
    "log append": (
        "cat >> log.md <<EOF\n- **Checks:** ran " f"{TICK}scripts/main-ci-status.sh{TICK}\nEOF"
    ),
}

ALLOWED = {
    "single-quoted delimiter": f"cat > m.md <<'EOF'\nrun {TICK}rm -rf x{TICK} later\nEOF",
    "double-quoted delimiter": f'cat > m.md <<"EOF"\nrun {TICK}x{TICK}\nEOF',
    "escaped delimiter": f"cat > m.md <<\\EOF\nrun {TICK}x{TICK}\nEOF",
    "escaped backticks": f"cat > m.md <<EOF\nthe hash is \\{TICK}$(git rev-parse HEAD)\\{TICK}\nEOF",
    "dollar-paren only": "cat > m.md <<EOF\nat $(date +%H:%M)\nEOF",
    "here-string": f"grep x <<< {TICK}echo hi{TICK}",
    "here-string with a word, then a tick line": f"cat <<<word\necho {TICK}date{TICK}\nword",
    "no heredoc": f"echo {TICK}date{TICK}",
    "tick after the heredoc ends": f"cat <<EOF\nplain\nEOF\necho {TICK}date{TICK}",
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_refused(name):
    r = run(REFUSED[name])
    assert r.returncode == 2, (name, r.stderr)
    assert "guard-heredoc-backticks: refused" in r.stderr


@pytest.mark.parametrize("name", sorted(ALLOWED))
def test_allowed(name):
    r = run(ALLOWED[name])
    assert r.returncode == 0, (name, r.stderr)


def test_bad_input_fails_open():
    r = subprocess.run(["bash", str(HOOK)], input="not json << `x`", capture_output=True, text=True)
    assert r.returncode == 0
