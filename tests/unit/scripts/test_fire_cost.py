"""fire-cost.py (2607): turns start at typed prompts, usage counts once per request, quiet is
'no mail sent and nothing staged outside dev/'."""

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "fire-cost.py"


def load():
    spec = importlib.util.spec_from_file_location("fire_cost", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def typed(text, ts):
    return {"type": "user", "promptSource": "typed", "timestamp": ts, "message": {"content": text}}


def resp(rid, ts, out=10, cmd=None):
    content = [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}] if cmd else []
    return {
        "type": "assistant",
        "requestId": rid,
        "timestamp": ts,
        "message": {"usage": {"input_tokens": 100, "output_tokens": out}, "content": content},
    }


def test_turns(tmp_path):
    m = load()
    t = "2026-12-11T18:00:00Z"
    recs = [
        typed("DUTY CYCLE TICK — X", t),
        resp("r1", t, cmd="git add dev/2026/12/11/x-log.md"),
        resp("r1", t),  # same request, second block: counted once
        {"type": "user", "isMeta": True, "timestamp": t, "message": {"content": "Base directory"}},
        resp("r2", t),  # still the fire's turn: skill text doesn't start a turn
        {
            "type": "user",
            "promptSource": "system",
            "timestamp": t,
            "message": {"content": "<task-n"},
        },
        typed("[MAIL WAKE — automatic] mail", t),
        resp("r3", t, cmd="python3 scripts/mail4.py send --to exec"),
        typed("DUTY CYCLE TICK — X", t),
        resp("r4", t, cmd="git add scripts/a.py dev/x.md"),
        {
            "type": "assistant",
            "isSidechain": True,
            "requestId": "s",
            "timestamp": t,
            "message": {"usage": {"input_tokens": 10**9}},
        },
    ]
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in recs) + "\nnot json\n")
    since = datetime(2026, 12, 1, tzinfo=timezone.utc)
    out = list(m.turns(p, since))
    assert [x["kind"] for x in out] == ["fire", "wake", "fire"]
    assert out[0]["cost"] == 2 * (100 + 5 * 10), "r1 once, r2 counted; sidechain ignored"
    assert not out[0]["send"] and not out[0]["outside"], "log-only fire is quiet"
    assert out[1]["send"]
    assert out[2]["outside"] and out[2]["cost"] == 150


def test_weighted_cache_forms():
    m = load()
    u = {
        "input_tokens": 1,
        "cache_read_input_tokens": 1000,
        "output_tokens": 2,
        "cache_creation": {"ephemeral_1h_input_tokens": 10, "ephemeral_5m_input_tokens": 4},
    }
    assert m.weighted(u) == 1 + 100 + 10 + 20 + 5
    assert m.weighted({"cache_creation_input_tokens": 8}) == 10


def test_never_prints_transcript_text(tmp_path):
    """HOST's condition (01M9K67R41): a secret-shaped string in a prompt and in a Bash command
    reaches neither stdout nor stderr."""
    import os
    import subprocess
    from datetime import timedelta

    # Made up, and built from parts so the file holds no credential-shaped run (staged scan, 2392).
    secret = "-".join(["sk", "ant", "api03", "FAKEFAKEFAKE0123456789SECRETSHAPED"])
    d = tmp_path / ".claude-pm" / "projects" / "-Users-xian-Development-piper-morgan-worktrees-cio"
    d.mkdir(parents=True)
    t = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    recs = [
        typed(f"DUTY CYCLE TICK {secret}", t),
        resp("r1", t, cmd=f"export KEY={secret}; git add dev/{secret}.md"),
        typed(f"[MAIL WAKE {secret}]", t),
        resp("r2", t, cmd=f"python3 scripts/mail4.py send --subject {secret}"),
    ]
    (d / "s.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    env = {**os.environ, "HOME": str(tmp_path)}
    r = subprocess.run(
        ["python3", str(SCRIPT), "--seats", "cio"], capture_output=True, text=True, env=env
    )
    assert r.returncode == 0, r.stderr
    assert "cio" in r.stdout and " 1 " in r.stdout, "the fire and the wake were counted"
    for part in (secret, "FAKEFAKE", "sk-ant", "SECRETSHAPED"):
        assert part not in r.stdout and part not in r.stderr


def test_seat_names_are_letters_and_digits(tmp_path):
    import subprocess

    r = subprocess.run(
        ["python3", str(SCRIPT), "--seats", "cio,../x"], capture_output=True, text=True
    )
    assert r.returncode == 2 and "letters and digits" in r.stderr
