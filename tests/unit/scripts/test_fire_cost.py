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
