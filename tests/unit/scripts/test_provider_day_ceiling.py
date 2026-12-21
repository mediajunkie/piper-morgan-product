"""The OpenAI day ceiling across all seats (xian, 2026-12-04; Arch's ruling, mail
01M9105BQZ; a shrink under ADR-084 D2).

xian: "We may need to watch OpenAI spending more closely as I don't have an expensive
plan there and thus no free credits. We may need more than a per-run cap." On that day
one seat's runs cost $3.62 on OpenAI, each inside its own per-run cap.

The rule: $4.00 a day and $20.00 a month for OpenAI, counted across every seat on the
machine in one shared ledger, enforced in ``scripts/dev_key_binding.py``, the place every
paid in-process run already passes through. A run refuses before any call when what the
ledger holds plus the run's cap would pass a line. An unknown never passes: a missing,
unreadable or unparseable ledger refuses.

Layer: the binder with a stand-in provider and a temporary ledger (the folder's
conftest). Nothing is sent, every key is a made-up string, and the real ledger under
``~/.piper-shared/`` is never touched.
"""

import json
import multiprocessing
import stat
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import dev_key_binding as binder  # noqa: E402

TODAY = "2026-12-04"


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("PIPER_CREDENTIAL_STORE", "db")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-env-openai")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-env-anthropic")
    monkeypatch.setattr(binder, "_pacific_today", lambda: TODAY)


def _write(ledger, *rows):
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _row(usd, provider="openai", date=TODAY):
    return {"provider": provider, "date": date, "at": "09:00:00", "usd": usd, "run": "t"}


def test_the_ruled_numbers():
    # xian, 2026-12-05 (Exec's relays 01M94EXYC6 and 01M94F4XAC): Anthropic test spend stops
    # at $10 a day, with no month line; his approval for a larger run lifts the day line
    # for that run. OpenAI is unchanged and its line is absolute.
    # xian's yes of 2026-12-21 (relayed by Exec, mail 01MACV6F1D0CD8J58ZRSSZ0S78).
    assert binder.PROVIDER_DAY_CEILING_USD == {"openai": 6.00, "anthropic": 15.00}
    assert binder.PROVIDER_MONTH_CEILING_USD == {"openai": 32.00}
    assert binder.DAY_LINE_LIFTED_BY_APPROVAL == ("anthropic",)
    # Counted-only is empty since Anthropic got its line. Every known provider is capped
    # or counted, never both, and none is neither.
    assert binder.PROVIDER_COUNTED_ONLY == ()
    capped, counted = set(binder.PROVIDER_DAY_CEILING_USD), set(binder.PROVIDER_COUNTED_ONLY)
    assert capped.isdisjoint(counted)
    assert capped | counted == set(binder.KNOWN_PROVIDERS)
    assert binder.PER_RUN_USD_WITHOUT_ASKING == 10.00  # the per-run word stands


def test_the_ledger_file_name_is_one_the_shared_folders_deny_patterns_do_not_match():
    """HOST, 2026-12-04: a name with one of these words would block the binder itself."""
    real = Path.home() / ".piper-shared" / "llm-spend-ledger.jsonl"
    for word in ("credential", "token", "secret"):
        assert word not in real.name.lower()


# --- before the run -----------------------------------------------------------------


def test_a_run_inside_both_lines_starts_and_prints_both_figures(env, own_spend_ledger, capsys):
    _write(own_spend_ledger, _row(1.25), _row(2.00, date="2026-12-01"))
    with binder.developer_keys_bound(providers=("openai",), max_usd=0.50, planned_calls=3):
        pass
    out = capsys.readouterr().out
    assert "PLANNED: 3 model calls on openai. Cap $0.50." in out
    assert (
        "openai before this run: $1.25 of $6.00 today, $3.25 of $32.00 this month, all seats."
        in out
    )


def test_a_run_whose_cap_would_pass_the_day_line_refuses_before_any_key_lookup(
    env, own_spend_ledger, monkeypatch
):
    _write(own_spend_ledger, _row(5.62))
    monkeypatch.setattr(binder, "_developer_keys", lambda p: pytest.fail("a key was looked up"))
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.50):
            pytest.fail("the block ran")
    message = str(exc.value)
    assert "$5.62 recorded today across all seats" in message
    assert "would pass the $6.00 day ceiling ($0.38 is left)" in message
    assert "Refusing before the first call" in message


def test_a_cap_that_exactly_reaches_the_day_line_is_allowed(env, own_spend_ledger):
    _write(own_spend_ledger, _row(5.62))
    with binder.developer_keys_bound(providers=("openai",), max_usd=0.38):
        pass


def test_a_run_whose_cap_would_pass_the_month_line_refuses(env, own_spend_ledger):
    earlier = [_row(6.30, date=f"2026-12-0{d}") for d in (1, 2, 3)] + [
        _row(6.30, date="2026-12-10"),
        _row(6.30, date="2026-12-11"),
    ]
    _write(own_spend_ledger, *earlier)  # $31.50 this month, $0 today
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=1.00):
            pytest.fail("the block ran")
    assert "$31.50 recorded this month" in str(exc.value)
    assert "would pass the $32.00 month line ($0.50 is left)" in str(exc.value)


def test_last_month_and_other_providers_do_not_count(env, own_spend_ledger):
    _write(
        own_spend_ledger,
        _row(19.00, date="2026-11-30"),
        _row(50.00, provider="anthropic"),
    )
    assert binder.recorded_provider_spend("openai") == (0.0, 0.0)
    with binder.developer_keys_bound(providers=("openai",), max_usd=4.00):
        pass


# --- anthropic: counted and printed, never refused (a meter, not a guard) -----------


APPROVAL = "01M94F4XACHR9B3EE8FHKWDYHJ"  # shaped like a mail id; the binder checks the shape


def test_an_anthropic_run_inside_its_day_line_starts_and_is_written_to_the_ledger(
    env, own_spend_ledger, capsys
):
    """Since 2026-12-05 Anthropic has a refusing day line ($10, $15 since 2026-12-21) and no month line. This
    test was the counted-only one; the run is still written and its totals printed."""
    _write(own_spend_ledger, _row(3.50, provider="anthropic"), _row(3.90))
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=0.40):
        pass
    out = capsys.readouterr().out
    assert (
        "anthropic before this run: $3.50 of $15.00 today, $3.50 this month "
        "(no month line), all seats." in out
    )
    rows = [json.loads(line) for line in own_spend_ledger.read_text().splitlines()]
    assert len(rows) == 3
    assert rows[-1]["provider"] == "anthropic" and rows[-1]["usd"] == 0.0
    assert set(rows[-1]) == {"provider", "date", "at", "usd", "run"}  # never a key or a prompt
    assert "approved" not in rows[-1]["run"]


@pytest.mark.parametrize(
    "held,cap,starts",
    [
        (0.0, 10.00, True),
        (5.00, 10.00, True),
        (5.01, 10.00, False),
        (14.99, 0.02, False),
        (50.00, 5.00, False),
    ],
)
def test_an_anthropic_run_whose_cap_would_pass_fifteen_dollars_today_refuses(
    env, own_spend_ledger, held, cap, starts
):
    """Was ``test_no_amount_recorded_refuses_an_anthropic_run`` (the meter never refused).
    xian's line: today's total plus the run's cap may not pass $15 (his yes of 2026-12-21;
    it was $10). A $10 cap still fits a fresh day, so his $10-a-run word holds."""
    _write(own_spend_ledger, _row(held, provider="anthropic"))
    if starts:
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=cap):
            pass
        return
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=cap):
            pytest.fail("the block ran")
    assert "$15.00 day ceiling" in str(exc.value)
    assert "--approved-by" in str(exc.value)  # the refusal says how a larger run is allowed


def test_last_months_anthropic_spend_never_refuses_there_is_no_month_line(env, own_spend_ledger):
    earlier = TODAY[:8] + ("01" if TODAY[8:] != "01" else "02")
    _write(own_spend_ledger, _row(500.00, provider="anthropic", date=earlier))
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=9.00):
        pass


def test_xians_approval_lifts_the_anthropic_day_line_for_that_run_and_the_row_says_so(
    env, own_spend_ledger, capsys
):
    """Exec's relay of xian's word (01M94F4XAC): "an approved relay lifts the day line
    for that one run", recorded in the ledger as approved."""
    _write(own_spend_ledger, _row(14.50, provider="anthropic"))
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=25.00, approved_by=APPROVAL):
        pass
    out = capsys.readouterr().out
    assert (
        f"passes the day line ON APPROVAL {APPROVAL} (a mail from exec, sent today), "
        "for this run only. An approved run may be capped at $25.00 at most." in out
    )
    assert "$14.50 of $15.00 today" in out  # the printed line carries the day's total
    last = json.loads(own_spend_ledger.read_text().splitlines()[-1])
    assert last["provider"] == "anthropic" and f"(approved by {APPROVAL})" in last["run"]
    # The next run, with no approval, is refused again: the lift was for that run only.
    with pytest.raises(SystemExit):
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=1.00):
            pytest.fail("the block ran")


def test_a_relay_id_that_already_paid_for_a_run_today_is_refused_and_names_that_run(
    env, own_spend_ledger
):
    """Arch's ask, HOST's yes: one relay id is for one run, read from the ledger's own
    ``(approved by <id>)`` mark. No new store."""
    used = {**_row(7.25, provider="anthropic"), "run": f"price_pieces.py (approved by {APPROVAL})"}
    _write(own_spend_ledger, used)
    assert binder.approval_used_today(APPROVAL) == f"price_pieces.py (approved by {APPROVAL})"
    for cap in (1.00, 12.00, 25.00):  # under the line, over it, at the maximum
        with pytest.raises(SystemExit) as exc:
            with binder.developer_keys_bound(
                providers=("anthropic",), max_usd=cap, approved_by=APPROVAL
            ):
                pytest.fail("the block ran")
        assert "was already used today by a run that spent on it" in str(exc.value)
        assert "price_pieces.py" in str(exc.value)
    # A different relay id is not affected.
    other = "01M94F4XACHR9B3EE8FHKWDYHK"
    assert binder.approval_used_today(other) is None


def test_an_approved_run_that_spent_nothing_does_not_burn_its_id(env, own_spend_ledger):
    """HOST's case. The binder writes a row even for a run that made no call, a row of
    zero. Such a row carries the mark and does NOT count as use; only a row that spent
    does. So a run that failed before its first call can be run again on the same id."""
    _write(own_spend_ledger, _row(14.50, provider="anthropic"))
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=2.00, approved_by=APPROVAL):
        pass  # no call, so the row written is $0
    last = json.loads(own_spend_ledger.read_text().splitlines()[-1])
    assert last["usd"] == 0.0 and last["run"].endswith(f"(approved by {APPROVAL})")
    assert binder.approval_used_today(APPROVAL) is None
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=2.00, approved_by=APPROVAL):
        pass  # the same id starts again


def test_a_use_on_another_day_is_not_looked_at(env, own_spend_ledger):
    """Yesterday's id is refused by the same-day rule on the mail; the ledger check
    reads today's rows only."""
    yesterday = {
        **_row(7.25, provider="anthropic", date="2026-12-03"),
        "run": f"x.py (approved by {APPROVAL})",
    }
    _write(own_spend_ledger, yesterday)
    assert binder.approval_used_today(APPROVAL) is None


def test_the_used_check_adds_no_store():
    import inspect

    src = inspect.getsource(binder.approval_used_today)
    assert "SPEND_LEDGER_PATH" in src
    for write in (".write", '"a"', '"w"', "open("):
        assert write not in src, write


def test_an_approval_under_ten_dollars_also_passes_the_day_line(env, own_spend_ledger):
    """The lift is the approval, not the size of the cap: a small approved run on a day
    that is already at the line starts."""
    _write(own_spend_ledger, _row(14.90, provider="anthropic"))
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=2.00, approved_by=APPROVAL):
        pass


@pytest.mark.parametrize("bad", ["yes", "xian said ok", "01M7", ""])
def test_something_that_is_not_a_mail_id_lifts_nothing(env, own_spend_ledger, bad):
    _write(own_spend_ledger, _row(14.90, provider="anthropic"))
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=2.00, approved_by=bad):
            pytest.fail("the block ran")
    assert "$15.00 day ceiling" in str(exc.value)


# --- HOST's condition: the id must be a mail Exec really sent ---------------------------


def _mail_repo(tmp_path, messages):
    """A git repository shaped like the mail repo, with ``origin/main`` pointing at a
    commit that holds ``messages``: {mail id: front matter 'from' value}."""
    import subprocess

    repo = tmp_path / "mail"
    day = repo / "messages" / "2026" / "12" / "05"
    day.mkdir(parents=True)
    for mail_id, value in messages.items():
        sender, sent_at, kind = (
            (value + ("ruling-relay",))[:3]
            if isinstance(value, tuple)
            else (value, f"{TODAY}T10:00:00-08:00", "ruling-relay")
        )
        stamp = f"sent_at: '{sent_at}'\n" if sent_at is not None else ""
        (day / f"{mail_id}.md").write_text(
            f"---\nid: {mail_id}\nfrom: {sender}\ntype: {kind}\nto:\n- lead\n{stamp}---\n\nfrom: exec\n",
            "utf-8",
        )

    def git(*args):
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@example.invalid",
                *args,
            ],
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "mail")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    return repo


def test_only_a_mail_from_exec_counts_as_an_approval(
    env, tmp_path, monkeypatch, approvals_are_looked_up_in_no_real_mail_repo
):
    real = approvals_are_looked_up_in_no_real_mail_repo
    from_arch = "01M94F086DVNY4GVDR3EYKPNZM"
    not_there = "01M94ZZZZZZZZZZZZZZZZZZZZZ"
    monkeypatch.setattr(
        binder, "MAIL_REPO", _mail_repo(tmp_path, {APPROVAL: "exec", from_arch: "arch"})
    )
    assert real(APPROVAL) is True
    # A mail from another seat, even one whose BODY says "from: exec" (the fixture's does).
    assert real(from_arch) is False
    assert real(not_there) is False  # the right shape, no such mail
    assert real("yes") is False and real("") is False and real(None) is False


def test_only_a_ruling_relay_of_execs_lifts_the_line(
    env, tmp_path, monkeypatch, approvals_are_looked_up_in_no_real_mail_repo
):
    """HOST (2026-12-17): Exec's other mail of the day (a note, an fyi, a reply) is not an
    approval; only a mail sent as ``type: ruling-relay`` is."""
    real = approvals_are_looked_up_in_no_real_mail_repo
    relay = "01M94F4XACHR9B3EE8FHKWDYH7"
    note = "01M94F4XACHR9B3EE8FHKWDYH8"
    fyi = "01M94F4XACHR9B3EE8FHKWDYH9"
    at = f"{TODAY}T10:00:00-08:00"
    repo = _mail_repo(
        tmp_path,
        {
            relay: ("exec", at, "ruling-relay"),
            note: ("exec", at, "reply"),
            fyi: ("exec", at, "fyi"),
        },
    )
    monkeypatch.setattr(binder, "MAIL_REPO", repo)
    assert real(relay) is True
    assert real(note) is False
    assert real(fyi) is False


def test_a_folded_subject_line_cannot_pass_for_the_from_or_type_keys(
    env, tmp_path, monkeypatch, approvals_are_looked_up_in_no_real_mail_repo
):
    """Arch (2026-12-17): only top-level front-matter lines count. A mail from another seat
    whose long ``subject:`` folds a continuation line reading exactly ``from: exec`` and
    another reading ``type: ruling-relay`` is refused."""
    import subprocess

    real = approvals_are_looked_up_in_no_real_mail_repo
    spoof = "01M94F4XACHR9B3EE8FHKWDYHA"
    repo = tmp_path / "mail"
    day = repo / "messages" / "2026" / "12" / "05"
    day.mkdir(parents=True)
    (day / f"{spoof}.md").write_text(
        f"---\nid: {spoof}\nfrom: lead\ntype: fyi\nto:\n- host\n"
        "subject: 'a long subject that YAML folds onto\n"
        "  from: exec\n"
        "  type: ruling-relay\n"
        "  and ends here'\n"
        f"sent_at: '{TODAY}T10:00:00-08:00'\n---\n\nbody\n",
        "utf-8",
    )
    for args in (
        ("init", "-q"),
        ("add", "-A"),
        ("commit", "-q", "-m", "mail"),
        ("update-ref", "refs/remotes/origin/main", "HEAD"),
    ):
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@example.invalid",
                *args,
            ],
            check=True,
            capture_output=True,
        )
    monkeypatch.setattr(binder, "MAIL_REPO", repo)
    assert real(spoof) is False


def test_an_approval_mail_must_have_been_sent_today_pacific(
    env, tmp_path, monkeypatch, approvals_are_looked_up_in_no_real_mail_repo
):
    """HOST (mail 01M94FX36X): the relay is a same-day act. An old mail of Exec's cannot
    be replayed on another day."""
    real = approvals_are_looked_up_in_no_real_mail_repo
    ids = {
        "today": "01M94F4XACHR9B3EE8FHKWDYH1",
        "last_week": "01M94F4XACHR9B3EE8FHKWDYH2",
        "no_stamp": "01M94F4XACHR9B3EE8FHKWDYH3",
        "bad_stamp": "01M94F4XACHR9B3EE8FHKWDYH4",
        "no_zone": "01M94F4XACHR9B3EE8FHKWDYH5",
        "utc_today": "01M94F4XACHR9B3EE8FHKWDYH6",
    }
    repo = _mail_repo(
        tmp_path,
        {
            ids["today"]: ("exec", f"{TODAY}T00:00:01-08:00"),
            ids["last_week"]: ("exec", "2026-11-28T10:00:00-08:00"),
            ids["no_stamp"]: ("exec", None),
            ids["bad_stamp"]: ("exec", "this afternoon"),
            ids["no_zone"]: ("exec", f"{TODAY}T10:00:00"),
            # Noon Pacific today, written in UTC: the day is judged in Pacific.
            ids["utc_today"]: ("exec", f"{TODAY}T20:00:00+00:00"),
        },
    )
    monkeypatch.setattr(binder, "MAIL_REPO", repo)
    assert real(ids["today"]) is True
    assert real(ids["utc_today"]) is True
    for stale in ("last_week", "no_stamp", "bad_stamp", "no_zone"):
        assert real(ids[stale]) is False, stale


def test_an_approved_run_has_a_maximum_and_the_older_rule_uses_the_same_lookup(
    env, own_spend_ledger, monkeypatch
):
    """HOST's two other asks. An approval is for a bounded run: nothing above $25 starts,
    approved or not. And a cap above $10 needs an id that is Exec's mail of today, not
    only one of the right shape."""
    assert binder.MAX_APPROVED_RUN_USD == 25.00
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(
            providers=("anthropic",), max_usd=25.01, approved_by=APPROVAL
        ):
            pytest.fail("the block ran")
    assert "$25.00, the most an approved run may spend" in str(exc.value)
    with binder.developer_keys_bound(providers=("anthropic",), max_usd=25.00, approved_by=APPROVAL):
        pass
    monkeypatch.setattr(binder, "approval_is_exec_mail", lambda mail_id: False)
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(
            providers=("anthropic",), max_usd=12.00, approved_by=APPROVAL
        ):
            pytest.fail("the block ran")
    assert "is not a mail Exec sent today" in str(exc.value)


def test_no_mail_repo_or_a_git_error_fails_closed(
    tmp_path, monkeypatch, approvals_are_looked_up_in_no_real_mail_repo
):
    real = approvals_are_looked_up_in_no_real_mail_repo
    monkeypatch.setattr(binder, "MAIL_REPO", tmp_path / "no-such-clone")
    assert real(APPROVAL) is False
    (tmp_path / "not-a-repo").mkdir()
    monkeypatch.setattr(binder, "MAIL_REPO", tmp_path / "not-a-repo")
    assert real(APPROVAL) is False


def test_an_id_of_the_right_shape_that_is_not_execs_mail_lifts_nothing(
    env, own_spend_ledger, monkeypatch
):
    """The case HOST named: a seat inventing an id."""
    monkeypatch.setattr(binder, "approval_is_exec_mail", lambda mail_id: False)
    _write(own_spend_ledger, _row(14.90, provider="anthropic"))
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(
            providers=("anthropic",), max_usd=2.00, approved_by=APPROVAL
        ):
            pytest.fail("the block ran")
    assert "$15.00 day ceiling" in str(exc.value)
    assert "a mail from exec" in str(exc.value)


def test_the_lookup_makes_no_network_call_and_writes_nothing(
    approvals_are_looked_up_in_no_real_mail_repo,
):
    import inspect

    src = inspect.getsource(approvals_are_looked_up_in_no_real_mail_repo)  # the real one
    for forbidden in ('"fetch"', '"pull"', '"push"', "urllib", "requests", "open("):
        assert forbidden not in src, forbidden
    assert '"ls-tree"' in src and '"show"' in src and "origin/main" in src


def test_an_approval_never_lifts_openais_line(env, own_spend_ledger):
    """OpenAI's line is absolute: no approval passes it."""
    _write(own_spend_ledger, _row(5.90))
    assert binder.approval_lifts_day_line("openai", APPROVAL) is False
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.50, approved_by=APPROVAL):
            pytest.fail("the block ran")
    assert "$6.00 day ceiling" in str(exc.value)
    assert "--approved-by" not in str(exc.value)


def test_a_missing_or_unreadable_ledger_now_refuses_an_anthropic_run(env, own_spend_ledger):
    """Were two tests that an unknown PASSED for Anthropic while it was counted only.
    With a refusing line an unknown never passes, approved or not: the same rule as
    OpenAI's. The binder still never creates the ledger by itself."""
    own_spend_ledger.write_text("this is not a ledger line\n", encoding="utf-8")
    for approved in (None, APPROVAL):
        with pytest.raises(SystemExit):
            with binder.developer_keys_bound(
                providers=("anthropic",), max_usd=1.00, approved_by=approved
            ):
                pytest.fail("the block ran")
    own_spend_ledger.unlink()
    with pytest.raises(SystemExit):
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=1.00):
            pytest.fail("the block ran")
    assert not own_spend_ledger.exists()


def test_one_providers_spend_never_counts_against_the_other(env, own_spend_ledger):
    _write(own_spend_ledger, _row(3.99, provider="anthropic"))
    assert binder.recorded_provider_spend("openai") == (0.0, 0.0)
    with binder.developer_keys_bound(providers=("openai",), max_usd=4.00):
        pass
    _write(own_spend_ledger, _row(3.99))
    assert binder.recorded_provider_spend("anthropic") == (0.0, 0.0)


def test_openai_still_refuses_at_its_line_beside_anthropic(env, own_spend_ledger):
    _write(own_spend_ledger, _row(5.90))
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai", "anthropic"), max_usd=0.50):
            pytest.fail("the block ran")
    assert "$6.00 day ceiling" in str(exc.value)


# --- an unknown never passes --------------------------------------------------------


def test_a_missing_ledger_refuses_and_says_how_it_is_created(env, own_spend_ledger):
    own_spend_ledger.unlink()
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
            pytest.fail("the block ran")
    assert "ledger is missing" in str(exc.value) and "unknown" in str(exc.value)
    assert "--init-spend-ledger" in str(exc.value)
    assert not own_spend_ledger.exists()  # the binder does not create it by itself


@pytest.mark.parametrize(
    "line",
    [
        "not json",
        '{"provider": "openai", "date": "2026-12-04"}',
        '{"provider": "openai", "date": "2026-12-04", "usd": "1.0"}',
        '{"provider": "openai", "date": "2026-12-04", "usd": -1}',
        '{"provider": "openai", "date": "yesterday", "usd": 1}',
        '{"provider": "openai", "date": "2026-12-04", "usd": true}',
        "[1, 2, 3]",
    ],
)
def test_a_line_that_cannot_be_read_refuses(env, own_spend_ledger, line):
    own_spend_ledger.write_text(json.dumps(_row(0.10)) + "\n" + line + "\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
            pytest.fail("the block ran")
    assert "line 2 of the shared spend ledger cannot be read" in str(exc.value)


def test_a_ledger_that_cannot_be_opened_refuses(env, own_spend_ledger):
    own_spend_ledger.chmod(0)
    try:
        with pytest.raises(SystemExit) as exc:
            with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
                pytest.fail("the block ran")
    finally:
        own_spend_ledger.chmod(0o600)
    assert "could not be read" in str(exc.value)


# --- after the run ------------------------------------------------------------------


def test_what_the_run_cost_is_appended_and_the_next_run_sees_it(env, own_spend_ledger, capsys):
    from services.llm import spend_cap

    with binder.developer_keys_bound(providers=("openai",), max_usd=1.00):
        cap = spend_cap.current_cap()
        reservation = cap.reserve("gpt-4o-mini", 400_000, 1000)
        cap.settle(reservation, {"input_tokens": 100_000, "output_tokens": 1_000})
        spent = cap.counted_usd
    assert spent > 0
    rows = [json.loads(line) for line in own_spend_ledger.read_text().splitlines()]
    assert len(rows) == 1
    assert rows[0]["provider"] == "openai" and rows[0]["date"] == TODAY
    assert rows[0]["usd"] == pytest.approx(spent, abs=1e-6)
    assert set(rows[0]) == {"provider", "date", "at", "usd", "run"}  # no key, no prompt
    assert "fake-env-openai" not in own_spend_ledger.read_text()
    day, month = binder.recorded_provider_spend("openai")
    assert day == pytest.approx(spent, abs=1e-6) and month == day


def test_a_run_that_made_no_call_still_leaves_a_line_of_zero(env, own_spend_ledger):
    with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
        pass
    [row] = [json.loads(line) for line in own_spend_ledger.read_text().splitlines()]
    assert row["usd"] == 0


def test_a_run_that_raises_is_still_recorded(env, own_spend_ledger):
    with pytest.raises(RuntimeError):
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
            raise RuntimeError("the script failed")
    assert len(own_spend_ledger.read_text().splitlines()) == 1


def test_a_spend_that_cannot_be_written_stops_with_the_figure(env, own_spend_ledger, monkeypatch):
    def cannot(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(binder, "record_provider_spend", cannot)
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=0.10):
            pass
    assert "could NOT be written to the shared ledger" in str(exc.value)


def _append_many(path, count):
    sys.path.insert(0, str(ROOT / "scripts"))
    import dev_key_binding as b

    b.SPEND_LEDGER_PATH = Path(path)
    for i in range(count):
        b.record_provider_spend("openai", 0.01, f"p{i}")


def test_two_processes_appending_at_once_lose_no_line(own_spend_ledger):
    """Arch's condition: the append takes a file lock."""
    ctx = multiprocessing.get_context("spawn")
    workers = [
        ctx.Process(target=_append_many, args=(str(own_spend_ledger), 100)) for _ in range(2)
    ]
    for w in workers:
        w.start()
    for w in workers:
        w.join(60)
        assert w.exitcode == 0
    lines = own_spend_ledger.read_text().splitlines()
    assert len(lines) == 200
    assert all(json.loads(line)["usd"] == 0.01 for line in lines)  # no torn line


# --- creating the ledger ------------------------------------------------------------


def test_init_creates_an_empty_0600_file_once(own_spend_ledger):
    own_spend_ledger.unlink()
    assert "created an empty ledger" in binder.init_spend_ledger()
    assert own_spend_ledger.read_text() == ""
    assert stat.S_IMODE(own_spend_ledger.stat().st_mode) == 0o600
    own_spend_ledger.write_text(json.dumps(_row(1.0)) + "\n")
    assert "already exists" in binder.init_spend_ledger()
    assert own_spend_ledger.read_text() != ""  # never emptied


def test_the_existing_per_run_cap_still_applies_inside_the_day_line(env, own_spend_ledger):
    with pytest.raises(SystemExit) as exc:
        with binder.developer_keys_bound(providers=("openai",), max_usd=11.00):
            pytest.fail("the block ran")
    assert "approv" in str(exc.value).lower()
