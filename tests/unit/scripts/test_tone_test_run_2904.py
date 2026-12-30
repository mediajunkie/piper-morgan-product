"""Issue 2904: the tone test's script, the parts that need no model and no database.

LAYER: the script's own functions on Arch's sample file and on made-up replies. The
whole-turn steps (a scratch account, the product's service, the recorder) are proved by
the script's ``--stub-proof`` mode on the local test database, not here.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import tone_test_run_2904 as tt  # noqa: E402


def test_the_sample_loads_as_twelve_turns_in_five_groups():
    turns = tt.load_turns()
    assert [t["id"] for t in turns] == [f"t{n:02d}" for n in range(1, 13)]
    counts = {}
    for t in turns:
        counts[t["group"]] = counts.get(t["group"], 0) + 1
    assert counts == tt.EXPECTED_GROUPS


def test_the_seeds_are_the_samples_own_contexts():
    by_id = {t["id"]: t for t in tt.load_turns()}
    assert by_id["t01"]["seed"] == {} and by_id["t01"]["earlier"] is None
    assert [n for n, _ in by_id["t05"]["seed"]["todos"]] == [
        "send the invoice",
        "review the beta notes",
        "book the venue",
    ]
    assert by_id["t10"]["seed"] is tt.SEEDS["t05"]  # "as t05"
    assert by_id["t12"]["seed"] is tt.SEEDS["t07"]  # "as t07"
    assert by_id["t10"]["earlier"][0] == "what's on my plate?"
    assert by_id["t11"]["earlier"] is not None and by_id["t11"]["seed"] == {}


def test_a_changed_sample_is_refused(tmp_path):
    text = tt.SAMPLE.read_text(encoding="utf-8")
    dropped = tmp_path / "dropped.md"
    dropped.write_text(
        "\n".join(x for x in text.splitlines() if not x.startswith("| t12 ")), encoding="utf-8"
    )
    with pytest.raises(SystemExit, match="groups changed"):
        tt.load_turns(dropped)
    renamed = tmp_path / "renamed.md"
    renamed.write_text(text.replace("`send the invoice`", "`send the bill`"), encoding="utf-8")
    with pytest.raises(SystemExit, match="no longer names"):
        tt.load_turns(renamed)
    assert len(tt.load_turns()) == 12  # control: the real file is accepted


def test_the_two_ends_are_the_samples():
    assert tt.ENDS == (("warm", 0.9), ("formal", 0.2))


def test_only_the_tone_line_may_differ():
    base = "You are Piper.\nMore lines.\nTone: {}"
    warm = {"system": base.format("warm."), "prompt": "User: hi"}
    formal = {"system": base.format("formal."), "prompt": "User: hi"}
    assert tt.only_the_tone_line_differs(warm, formal)
    assert not tt.only_the_tone_line_differs(warm, warm)  # no difference at all
    other = {"system": base.format("formal.").replace("More", "Other"), "prompt": "User: hi"}
    assert not tt.only_the_tone_line_differs(warm, other)  # a second line differs
    asked = {"system": formal["system"], "prompt": "User: hello"}
    assert not tt.only_the_tone_line_differs(warm, asked)  # the message differs
    longer = {"system": formal["system"] + "\nextra", "prompt": "User: hi"}
    assert not tt.only_the_tone_line_differs(warm, longer)


def test_reply_is_model_text_is_true_only_when_the_reply_is_the_models_words():
    said = "You have three open to-dos. The invoice is overdue."
    assert tt.reply_is_model_text(said, said + "\n")[0]
    assert tt.reply_is_model_text(said, "You have  three open to-dos.\nThe invoice is overdue.")[0]
    assert not tt.reply_is_model_text(said, "Here is what I can do:\n- lists\n- reminders")[0]
    assert tt.reply_is_model_text(None, said) == (False, 0.0)
    assert tt.reply_is_model_text(said, "") == (False, 0.0)


def test_controls_follow_archs_list_then_turn_order_and_alternate_ends():
    all_twelve = [f"t{n:02d}" for n in range(1, 13)]
    assert tt.choose_controls(all_twelve) == [
        {"turn": "t01", "end": "warm"},
        {"turn": "t04", "end": "formal"},
        {"turn": "t06", "end": "warm"},
        {"turn": "t08", "end": "formal"},
        {"turn": "t10", "end": "warm"},
        {"turn": "t12", "end": "formal"},
    ]
    some = ["t02", "t03", "t04", "t05", "t08", "t09", "t12"]
    picked = tt.choose_controls(some)
    assert [c["turn"] for c in picked] == ["t04", "t08", "t12", "t02", "t03", "t05"]
    assert [c["end"] for c in picked] == ["warm", "formal", "warm", "formal", "warm", "formal"]
    assert tt.choose_controls(["t03"]) == [{"turn": "t03", "end": "warm"}]
    assert tt.choose_controls([]) == []


def _replies(turns, repeats=3):
    return {
        (t, end, r): f"{t} {end} reply {r}"
        for t in turns
        for end in ("warm", "formal")
        for r in range(1, repeats + 1)
    }


def test_pairs_hide_the_ends_and_the_key_holds_them():
    turns = ["t02", "t05", "t08"]
    controls = tt.choose_controls(turns)
    shown, key = tt.build_pairs(_replies(turns), controls, 3)
    assert len(shown) == len(key) == 3 * 3 + len(controls)
    assert [p["pair"] for p in shown] == list(range(1, len(shown) + 1))
    for p, k in zip(shown, key):
        assert set(p) == {"pair", "turn", "A", "B"}  # no end, no kind
        assert p["pair"] == k["pair"] and p["turn"] == k["turn"]
        if k["kind"] == "real":
            assert {k["A"], k["B"]} == {"warm", "formal"}
            assert f" {k['A']} reply" in p["A"] and f" {k['B']} reply" in p["B"]
        else:
            assert k["A"] == k["B"]
            assert p["A"] != p["B"]  # two different repeats of the one end
            assert f" {k['A']} reply 1" in p["A"] and f" {k['B']} reply 2" in p["B"]
    assert sum(1 for k in key if k["kind"] == "control") == len(controls)
    text = tt.pairs_markdown(shown)
    assert text.count("## Pair ") == len(shown)
    assert "control" not in text and "0.9" not in text and "0.2" not in text


def test_the_shuffle_is_the_same_every_time_and_mixes_the_sides():
    turns = [f"t{n:02d}" for n in range(1, 13)]
    one = tt.build_pairs(_replies(turns), tt.choose_controls(turns), 3)
    two = tt.build_pairs(_replies(turns), tt.choose_controls(turns), 3)
    assert one == two
    real = [k for k in one[1] if k["kind"] == "real"]
    assert len(real) == 36 and len(one[1]) == 42
    warm_as_a = sum(1 for k in real if k["A"] == "warm")
    assert 0 < warm_as_a < 36  # the warm reply is not always on one side


def test_the_scratch_cleanup_removes_only_scratch_rows():
    last = tt._CLEANUP[-1]
    assert last.startswith("DELETE FROM users") and "username LIKE :prefix" in last
    for sql in tt._CLEANUP:
        assert sql.startswith("DELETE FROM ") and " WHERE " in sql, sql
    assert tt.SCRATCH_PREFIX == "tone2904-"


def test_the_script_names_no_provider_key_and_refuses_an_out_folder_in_the_repo():
    source = (ROOT / "scripts/tone_test_run_2904.py").read_text(encoding="utf-8")
    assert "PIPER_SEAT_" not in source and "API_KEY" not in source
    assert '"--out must be outside the repository"' in source
    assert "developer_keys_bound(" in source and "require=True" in source
