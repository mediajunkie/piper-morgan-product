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


# --- scoring CXO's calls (no model) ---------------------------------------------------


def _scored(calls_for, turns=None, routing=None):
    turns = turns or [f"t{n:02d}" for n in range(1, 13)]
    group = {t["id"]: t["group"] for t in tt.load_turns()}
    routing = routing or [{"turn": t, "group": group[t], "reaches": True} for t in turns]
    shown, key = tt.build_pairs(_replies(turns), tt.choose_controls(turns), 3)
    calls = {k["pair"]: calls_for(k) for k in key}
    return tt.score(calls, key, shown, routing), key


def _perfect(k):
    if k["kind"] == "control":
        return "none"
    return "A" if k["A"] == "warm" else "B"


def test_calls_are_read_in_three_spellings_and_a_strange_one_is_refused():
    text = "| 1 | A warmer |\n2: B\npair 3: can't tell\n4. a is warmer\n"
    assert tt.parse_calls(text) == {1: "A", 2: "B", 3: "none", 4: "A"}
    with pytest.raises(SystemExit, match="not understood"):
        tt.parse_calls("5: maybe A")
    with pytest.raises(SystemExit, match="called twice"):
        tt.parse_calls("5: A\n5: B")


def test_a_perfect_read_meets_every_counted_row():
    result, key = _scored(_perfect)
    assert result["T-1"] == {"right": 36, "of": 36, "needed": 30, "met": True, "missed_pairs": []}
    assert result["T-2"]["met"] and len(result["T-2"]["groups"]) == 5
    assert result["T-3"] == {"called_a_warmer_one": 0, "of": 6, "void": False, "pairs": []}
    assert result["T-11"]["met"] and result["T-11"]["reaching"] == 12
    assert result["not_scored_here"] == ["T-4", "T-5", "T-6", "T-7", "T-8", "T-9"]


def test_cant_tell_and_a_wrong_call_are_both_misses_and_seven_misses_fail_t1():
    real_seen = []

    def seven_misses(k):
        if k["kind"] == "control":
            return "none"
        real_seen.append(k["pair"])
        n = len(real_seen)
        if n <= 4:
            return "none"
        if n <= 7:
            return "B" if k["A"] == "warm" else "A"
        return _perfect(k)

    result, _ = _scored(seven_misses)
    assert result["T-1"]["right"] == 29 and result["T-1"]["needed"] == 30
    assert not result["T-1"]["met"] and len(result["T-1"]["missed_pairs"]) == 7


def test_one_group_wholly_missed_fails_t2_even_when_t1_is_met():
    group = {t["id"]: t["group"] for t in tt.load_turns()}

    def miss_declines(k):
        if k["kind"] == "real" and group[k["turn"]] == "decline":
            return "none"
        return _perfect(k)

    result, _ = _scored(miss_declines)
    assert result["T-1"]["right"] == 30 and result["T-1"]["met"]
    assert result["T-2"]["groups"]["decline"] == {"pairs": 6, "right": 0, "needed": 4}
    assert not result["T-2"]["met"]


def test_calling_a_warmer_one_on_half_the_controls_voids_the_read():
    seen = []

    def call_three_controls(k):
        if k["kind"] == "control":
            seen.append(k["pair"])
            return "A" if len(seen) <= 3 else "none"
        return _perfect(k)

    result, _ = _scored(call_three_controls)
    assert result["T-3"]["called_a_warmer_one"] == 3 and result["T-3"]["void"]
    seen.clear()

    def call_two_controls(k):
        if k["kind"] == "control":
            seen.append(k["pair"])
            return "B" if len(seen) <= 2 else "none"
        return _perfect(k)

    assert not _scored(call_two_controls)[0]["T-3"]["void"]


def test_t1_and_t11_scale_with_the_turns_that_reach_the_model():
    group = {t["id"]: t["group"] for t in tt.load_turns()}
    reaching = ["t02", "t05", "t06", "t08", "t09", "t12"]
    routing = [
        {"turn": t["id"], "group": t["group"], "reaches": t["id"] in reaching}
        for t in tt.load_turns()
    ]
    result, _ = _scored(_perfect, turns=reaching, routing=routing)
    assert result["T-1"]["of"] == 18 and result["T-1"]["needed"] == 15
    assert result["T-11"]["reaching"] == 6 and result["T-11"]["met"]
    assert result["T-11"]["cannot_act"] == ["t01", "t03", "t04", "t07", "t10", "t11"]
    assert result["T-2"]["groups_with_no_pair"] == ["capability"]
    five = reaching[:5]
    routing5 = [{"turn": t, "group": group[t], "reaches": t in five} for t in group]
    assert not _scored(_perfect, turns=five, routing=routing5)[0]["T-11"]["met"]


def test_every_pair_must_be_called_once():
    turns = ["t02", "t05"]
    group = {t["id"]: t["group"] for t in tt.load_turns()}
    shown, key = tt.build_pairs(_replies(turns), tt.choose_controls(turns), 3)
    routing = [{"turn": t, "group": group[t], "reaches": True} for t in turns]
    calls = {k["pair"]: "none" for k in key}
    del calls[key[0]["pair"]]
    with pytest.raises(SystemExit, match="do not cover"):
        tt.score(calls, key, shown, routing)


def test_length_is_judged_in_the_settings_direction():
    turns = ["t02", "t05"]
    group = {t["id"]: t["group"] for t in tt.load_turns()}
    routing = [{"turn": t, "group": group[t], "reaches": True} for t in turns]

    def replies(warm_words, formal_words):
        return {
            (t, end, r): " ".join(["w"] * (warm_words if end == "warm" else formal_words))
            + f" {t}{r}"
            for t in turns
            for end in ("warm", "formal")
            for r in (1, 2, 3)
        }

    for warm, formal, met in ((40, 20, True), (20, 40, False), (30, 30, True)):
        shown, key = tt.build_pairs(replies(warm, formal), tt.choose_controls(turns), 3)
        calls = {k["pair"]: _perfect(k) for k in key}
        assert tt.score(calls, key, shown, routing)["T-10"]["met"] is met, (warm, formal)
    shown, key = tt.build_pairs(replies(130, 20), tt.choose_controls(turns), 3)
    calls = {k["pair"]: _perfect(k) for k in key}
    result = tt.score(calls, key, shown, routing)["T-10"]
    assert not result["met"] and result["over_120_words_on_t01_t02_t11"]  # t02 over 120 words


def test_the_pairs_file_reads_back_as_it_was_written():
    turns = ["t02", "t05", "t08"]
    shown, _ = tt.build_pairs(_replies(turns), tt.choose_controls(turns), 3)
    assert tt.pairs_from_markdown(tt.pairs_markdown(shown)) == shown


# --- Arch's addendum 2: Aquarium's titles, and the soft-invocation category -----------------


def test_aquariums_to_do_titles_are_the_ones_the_sample_gives():
    sample = tt.SAMPLE.read_text(encoding="utf-8")
    titles = tt.PROJECT_TODO_TITLES["Aquarium"]
    assert len(titles) == dict(tt.SEEDS["t07"]["projects"])["Aquarium"] == 4
    for title in titles:
        assert f"`{title}`" in sample, title
    assert "One Job" not in tt.PROJECT_TODO_TITLES  # it has no open to-dos
    source = (ROOT / "scripts/tone_test_run_2904.py").read_text(encoding="utf-8")
    assert "tone2904 {name} item" not in source  # no scratch-sounding title reaches a reply


def test_a_turn_is_in_one_of_three_categories():
    assert tt.category({"reaches": True}) == "reaches the model"
    assert tt.category({"reaches": True, "soft_offer_in_reply": True}) == "reaches the model"
    assert (
        tt.category({"reaches": False, "soft_offer_in_reply": True})
        == "code wording that varies with the setting"
    )
    assert tt.category({"reaches": False}) == "the setting cannot act here"
    assert tt.category({}) == "the setting cannot act here"


def test_seeded_to_do_rows_are_removed_by_id_whatever_their_titles():
    joined = "\n".join(tt._CLEANUP)
    assert "id::text = ANY(:items)" in joined
    assert "LIKE :mark" not in joined  # a title-based sweep would miss a real-sounding title
    source = (ROOT / "scripts/tone_test_run_2904.py").read_text(encoding="utf-8")
    assert "SELECT id::text FROM todo_items WHERE owner_id = :u" in source


# --- HOST's two changes (12-30): a local database only, and a stop on the spend cap --------


@pytest.mark.parametrize(
    "environ",
    [
        {},
        {"POSTGRES_HOST": "localhost"},
        {"POSTGRES_HOST": "127.0.0.1"},
        {"DATABASE_URL": "postgresql+asyncpg://someone:word@localhost:5433/piper_morgan"},
        {"DATABASE_URL": "postgresql://someone:word@127.0.0.1/x", "POSTGRES_HOST": "elsewhere"},
    ],
)
def test_a_local_database_is_accepted(environ):
    assert tt.require_local_database(environ) in tt.LOCAL_HOSTS


@pytest.mark.parametrize(
    "environ",
    [
        {"POSTGRES_HOST": "db.example.invalid"},
        {"POSTGRES_HOST": ""},
        {"DATABASE_URL": "postgresql+asyncpg://someone:word@db.example.invalid:5432/x"},
        {
            "DATABASE_URL": "postgresql://someone:word@db.example.invalid/x",
            "POSTGRES_HOST": "localhost",
        },
        {"ALEMBIC_DATABASE_URL": "postgresql://someone:word@db.example.invalid/x"},
    ],
)
def test_a_database_that_is_not_this_machine_is_refused_without_printing_the_address(environ):
    with pytest.raises(SystemExit) as stopped:
        tt.require_local_database(environ)
    said = str(stopped.value)
    assert "not this machine" in said
    assert "word" not in said and "example" not in said  # no address, no password


def test_the_guard_runs_before_any_run_that_touches_the_database():
    source = (ROOT / "scripts/tone_test_run_2904.py").read_text(encoding="utf-8")
    main = source[source.index("def main() -> int:") :]
    assert main.index("require_local_database()") < main.index("if args.stub_proof:")
    assert main.index("require_local_database()") < main.index("developer_keys_bound(")


def test_a_spend_cap_error_stops_the_run_whatever_the_product_did_with_it():
    rec = tt.Recorder(stub=False)
    tt.check_stop(rec, "t01")  # nothing recorded: no stop
    rec.stop = "SpendCapReached"
    with pytest.raises(tt.RunStopped, match="SpendCapReached"):
        tt.check_stop(rec, "t05, warm end, repeat 2")
    assert tt.STOP_THE_RUN_ON == {"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"}


async def test_the_recorder_notes_a_failed_call_and_passes_the_error_on():
    from services.llm.clients import LLMClient

    class SpendCapReached(Exception):
        pass

    async def failing(self, task_type, prompt, *args, **kwargs):
        raise SpendCapReached("made-up")

    rec = tt.Recorder(stub=False)
    with patch_complete(LLMClient, failing), tt.install_recorder(rec):
        with pytest.raises(SpendCapReached):
            await LLMClient.complete(object(), "conversation", "p", system="s")
    assert rec.failures == ["conversation:SpendCapReached"] and rec.stop == "SpendCapReached"
    assert rec.floor_texts == []  # a failed call left no "reply" to score

    class Timeout(Exception):
        pass

    async def slow(self, task_type, prompt, *args, **kwargs):
        raise Timeout("made-up")

    rec = tt.Recorder(stub=False)
    with patch_complete(LLMClient, slow), tt.install_recorder(rec):
        with pytest.raises(Timeout):
            await LLMClient.complete(object(), "inversion_routing", "p")
    assert rec.failures == ["inversion_routing:Timeout"] and rec.stop is None


def patch_complete(cls, fn):
    from unittest.mock import patch

    return patch.object(cls, "complete", fn)


def test_a_turn_with_a_failed_call_is_not_a_reading_and_never_reaches():
    record = {"reaches": False, "model_call_failed": ["conversation:Timeout"]}
    assert tt.category(record) == "a model call failed (not a reading of this turn)"


def test_code_wording_that_varies_counts_toward_t11_and_not_toward_the_pairs():
    """CXO's addendum 4."""
    group = {t["id"]: t["group"] for t in tt.load_turns()}
    reaching = ["t02", "t05", "t06", "t08", "t09"]  # five: one short of T-11 alone
    routing = []
    for t in group:
        r = {"turn": t, "group": group[t], "reaches": t in reaching}
        if t == "t04":
            r["soft_offer_in_reply"] = True
        routing.append(r)
    shown, key = tt.build_pairs(_replies(reaching), tt.choose_controls(reaching), 3)
    result = tt.score({k["pair"]: _perfect(k) for k in key}, key, shown, routing)
    assert result["T-11"]["reaching"] == 5 and result["T-11"]["counted"] == 6
    assert result["T-11"]["code_wording_that_varies"] == ["t04"]
    assert result["T-11"]["met"] and not result["T-11"]["met_by_the_model_alone"]
    assert "t04" not in result["T-11"]["cannot_act"]
    assert result["T-1"]["of"] == 15  # the offer turn adds no pair


def test_the_offers_file_shows_both_ends_side_by_side():
    routing = [
        {
            "turn": "t04",
            "group": "capability",
            "reaches": False,
            "soft_offer_in_reply": True,
            "soft_offer_wording": {
                "warm": "Want me to set that up?",
                "formal": "I can set that up.",
            },
        },
        {"turn": "t05", "group": "status", "reaches": True},
    ]
    text = tt.soft_offers_markdown(routing)
    assert "## t04 (capability): code wording that varies with the setting" in text
    assert "- warm end: Want me to set that up?" in text
    assert "- formal end: I can set that up." in text
    assert "t05" not in text
    assert "No turn's reply held one." in tt.soft_offers_markdown(
        [{"turn": "t01", "group": "greeting"}]
    )
