"""mail4.py send: the git-state refusal and the --evidence numbers trial (CIO, 2026-12-07).

xian's go via Exec 01M997KV2D on CIO's 01M9943G37. CIO's one-week count (dev/2026/12/07/
claims-ahead-of-check-count-2026-12-07.md) found 9 of 65 same-day corrections were a mail naming git
state that wasn't so: a hash typed or replaced, a placeholder where a hash belonged, a branch said to
be on origin after its push was refused.

Pinned here:
- a 10/11/12/40-character hex token with a digit and a letter is a hash; 7, 8 and 14 characters are
  not checked (other repos' short forms, content hashes, Fly machine ids); a quoted line or a code
  fence is someone else's text and is not checked;
- a branch is checked when it follows `origin/`, or sits within a clause of "on origin"; a sentence
  about deleting or not having a branch is skipped, and so is a glob (`origin/lead/*`);
- placeholders: `<sha>` after commit/hash/sha outside backticks, x-runs, all-zero hashes, and a
  short hash cut with an ellipsis (`7f…`) even in backticks;
- the refusal returns 2 and sends nothing; --git-unchecked REASON sends with the reason and the
  problems in the footer; a checker that raises fails open;
- --evidence warns (never refuses) on numbers found in none of the files, and the message records
  how many it checked and which didn't match.
"""

import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def mail4(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mail4_gs", ROOT / "scripts" / "mail4.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.delenv("PIPER_MAIL4_REQUIRE_READ", raising=False)
    return mod


def test_hash_tokens_take_the_quoted_lengths_only(mail4):
    text = (
        "Landed `2eeaf95fec` and 4cc1e763cb10 and "
        + "a" * 39
        + "1. Not: 7756b594, 86dd34aee52d58, deadbeefca (no digit? has none), 1234567890, "
        "the uuid 1f0970fd-60b7-4623-a166-a585af663839."
    )
    assert mail4.hash_tokens(text) == ["2eeaf95fec", "4cc1e763cb10", "a" * 39 + "1"]


def test_quoted_lines_and_fences_are_not_checked(mail4):
    text = "> you wrote aa1d11a9c4\n```\ngit show bb1d11a9c4\n```\nmine: cc1d11a9c4"
    assert mail4.hash_tokens(text) == ["cc1d11a9c4"]


def test_branch_tokens(mail4):
    t = mail4.branch_tokens
    assert t("compare origin/main..HEAD") == ["main"]
    assert t("The branch is on origin for your reads: `lead/2547-account-cap`, four commits.") == [
        "lead/2547-account-cap"
    ]
    assert t("Branch `lead/2547-slack-precheck` on origin, one commit.") == [
        "lead/2547-slack-precheck"
    ]
    assert t("it pushed to origin/claude/cio-cycle.") == ["claude/cio-cycle"]
    assert t("deleted origin/lead/2301-project-read and the rest") == []
    assert t("`lead/x` is not on origin yet") == []
    assert t("every branch matching origin/lead/* goes") == []


def test_a_file_path_is_not_a_branch(mail4):
    """CIO 12-23: `docs/.../methodology-61-....md (commit x, on origin/main)` was refused as a branch."""
    t = mail4.branch_tokens
    assert t(
        "Entry: `docs/internal/development/methodology-core/methodology-61-READ.md` (commit 4ef7ebb5c5, on origin/main)."
    ) == ["main"]
    assert t("`docs/a/b.py` and `fix/c.yml` are on origin") == []
    assert t("Branch `docs/2801-readme` on origin, one commit.") == ["docs/2801-readme"]


def test_placeholders(mail4):
    p = mail4.placeholder_tokens
    assert p("the seed fix is commit `7f…`, one hunk") == ["`7f…`"]
    assert p("commit <sha> landed") == ["commit <sha>"]
    assert p("run `git show <sha>` to see it") == []
    assert p("hash 0000000 on main") == ["0000000"]
    assert p("content hash `7756b594…`") == []
    assert p("`7f…` here and `7f…` again") == ["`7f…`"]


def test_a_short_number_with_an_ellipsis_is_not_a_cut_hash(mail4):
    """2671: Arch's 12-13 review quoted `01...` and `01…` as regex examples and was refused."""
    p = mail4.placeholder_tokens
    assert p("the pattern catches `01...` and `01…` in prose") == []
    assert p("rows `12…` to `99…`") == []
    assert p("cut short: `a1b2c…` and `3f9e0d...`") == ["`a1b2c…`", "`3f9e0d...`"]
    assert p("`7f…`, `f7…` and `1a2…`") == ["`7f…`", "`f7…`", "`1a2…`"]


def test_problems_name_each_failure(mail4):
    text = "Landed `aa1d11a9c4`; branch `lead/gone-now` is on origin; commit <sha> too."
    problems, notes = mail4.git_state_problems(
        text, heads_fn=lambda: {"main"}, missing_fn=lambda hs: list(hs)
    )
    assert problems == [
        "placeholder where a hash should be: commit <sha>",
        "no repo here has commit aa1d11a9c4",
        "origin has no branch lead/gone-now",
    ]
    assert notes == []


def test_unreadable_origin_is_a_note_not_a_refusal(mail4):
    problems, notes = mail4.git_state_problems(
        "see origin/claude/x", heads_fn=lambda: None, missing_fn=lambda hs: []
    )
    assert problems == [] and notes


def test_missing_hashes_reads_real_repos(mail4, tmp_path):
    head = mail4.subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    assert mail4.missing_hashes([head[:10], "ab12ab12ab"], repos=[ROOT]) == ["ab12ab12ab"]


def _args(**kw):
    base = dict(
        as_role="cio",
        to=["cio"],
        cc=None,
        type="fyi",
        subject="s",
        due="none",
        in_reply_to=None,
        body_file=None,
        requires_ack=None,
        require_read=False,
        ignore_unread=None,
        git_unchecked=None,
        evidence=None,
    )
    base.update(kw)
    return types.SimpleNamespace(**base)


@pytest.fixture
def sender(mail4, monkeypatch, tmp_path):
    sent = {}
    monkeypatch.setattr(mail4, "fetch_tip", lambda: "tip")
    monkeypatch.setattr(mail4, "load_roles", lambda tip: {"cio": {"pilot": True}})

    def fake_commit(changes, message):
        ((path, fn),) = changes.items()
        sent["text"] = fn(None)
        return "c" * 40

    monkeypatch.setattr(mail4, "commit", fake_commit)

    def send(body, **kw):
        f = tmp_path / "body.md"
        f.write_text(body)
        sent.clear()
        rc = mail4.cmd_send(_args(body_file=str(f), **kw))
        return rc, sent.get("text")

    return send


def test_send_refuses_and_override_footers(mail4, sender, monkeypatch, capsys):
    monkeypatch.setattr(
        mail4, "git_state_problems", lambda text: (["no repo here has commit aa1d11a9c4"], [])
    )
    rc, text = sender("landed aa1d11a9c4")
    assert rc == 2 and text is None
    assert "NOT SENT (git-state check" in capsys.readouterr().err
    rc, text = sender("landed aa1d11a9c4", git_unchecked="hash is in the website repo")
    assert rc == 0
    assert (
        "Git state not confirmed here (no repo here has commit aa1d11a9c4); reason: hash is in"
        in text
    )
    rc, _ = sender("x", git_unchecked="  ")
    assert rc == 2


def test_a_broken_checker_fails_open(mail4, sender, monkeypatch, capsys):
    def boom(text):
        raise OSError("no git")

    monkeypatch.setattr(mail4, "git_state_problems", boom)
    rc, text = sender("landed aa1d11a9c4")
    assert rc == 0 and text
    assert "git-state check failed" in capsys.readouterr().err


def test_body_numbers_skip_dates_times_and_ids(mail4):
    body = (
        "On 2026-12-07 at 15:23 the meter read 60% (12-06: 55%). 0.67 an hour; 1,542 mails; "
        "mail 01M993T01R; hash 2eeaf95fec; issue 2547; 3 hours."
    )
    # Since 12-14 an issue reference is a name, not a count (trial week one: 33 of 111 unmatched).
    assert mail4.body_numbers(body) == ["60", "55", "0.67", "1542"]


def test_evidence_warns_records_and_still_sends(mail4, sender, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(mail4, "git_state_problems", lambda text: ([], []))
    ev = tmp_path / "ev.txt"
    ev.write_text("seven_day=60%\nrows: 1542\n")
    rc, text = sender("The meter read 60% on 1,542 rows and 61 more.", evidence=[str(ev)])
    assert rc == 0
    assert "1 of 3 number(s)" in capsys.readouterr().err
    assert "evidence:\n  numbers: 3\n  unmatched:\n  - '61'\n" in text


def test_without_evidence_no_record(mail4, sender, monkeypatch):
    monkeypatch.setattr(mail4, "git_state_problems", lambda text: ([], []))
    rc, text = sender("60% today")
    assert rc == 0 and "evidence:" not in text


def test_an_ambiguous_prefix_with_a_commit_counts_as_found(mail4, monkeypatch):
    err = (
        "error: short object ID 5e7cef31e3 is ambiguous\nhint: The candidates are:\n"
        "hint:   5e7cef31e3a commit 2026-12-07 - one\nhint:   5e7cef31e3b blob\n"
        "fatal: Not a valid object name 5e7cef31e3^{commit}\n"
    )
    monkeypatch.setattr(
        mail4.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=128, stderr=err, stdout=""),
    )
    assert mail4._has_commit(ROOT, "5e7cef31e3") is True
    blobs_only = err.replace(" commit 2026-12-07 - one", " blob")
    monkeypatch.setattr(
        mail4.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(returncode=128, stderr=blobs_only, stdout=""),
    )
    assert mail4._has_commit(ROOT, "5e7cef31e3") is False


def _repo_with_two_commits_sharing_a_prefix(tmp_path, run):
    """A temporary repository in which two commits share a 4-character prefix, and that
    prefix. One ``git fast-import`` stream of 1500 commits with fixed names, dates and
    messages, so the hashes are the same on every machine. Issue 2697: the test used to
    look for an ambiguous prefix of the checkout's own HEAD and skipped when there was none."""
    import os

    repo = tmp_path / "ambiguous"
    repo.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1"}

    def git(*args, stdin=None):
        r = run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, env=env, input=stdin
        )
        assert r.returncode == 0, r.stderr
        return r.stdout

    git("init", "-q")
    stream = "".join(
        f"commit refs/heads/made\ncommitter t <t@example.invalid> 1797465600 +0000\n"
        f"data {len(str(n))}\n{n}\n"
        for n in range(1500)
    )
    git("fast-import", "--quiet", stdin=stream)
    seen = set()
    for sha in git("rev-list", "refs/heads/made").split():
        if sha[:4] in seen:
            return repo, sha[:4]
        seen.add(sha[:4])
    raise AssertionError("no two of 1500 commits share a 4-character prefix")


def test_a_real_ambiguous_prefix(mail4, tmp_path):
    repo, prefix = _repo_with_two_commits_sharing_a_prefix(tmp_path, mail4.subprocess.run)
    r = mail4.subprocess.run(
        ["git", "-C", str(repo), "cat-file", "-e", f"{prefix}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    # git itself calls it ambiguous, so the branch under test is the one that runs.
    assert r.returncode != 0 and "is ambiguous" in r.stderr
    assert mail4._has_commit(repo, prefix) is True


def test_evidence_matches_by_value(mail4):
    ev = "seven_day=65.0% resets 2026-12-11T04:59\nrate 0.778\n"
    assert mail4.unmatched_numbers("65% now; 0.778 an hour; 0.78 rounded; 12 more", ev) == [
        "0.78",
        "12",
    ]


def test_issue_references_are_not_counts(mail4):
    body = "issue 2660, issues 2577 and 2578, #2649, PR 12; 1,542 rows and 26 sends."
    assert mail4.body_numbers(body) == ["1542", "26"]


def test_a_ratio_of_two_vouched_body_numbers_is_derived(mail4):
    ev = "sent with evidence: 26\nflagged: 24\nnumbers 309 unmatched 111\n"
    body = "24 of 26 flagged (0.92, 92%); 111 of 309 (36%); 0.5 and 47% from nowhere."
    assert mail4.unmatched_numbers(body, ev) == ["0.5", "47"]


def test_a_ratio_needs_both_numbers_in_the_body(mail4):
    """A large evidence file can't vouch for any decimal by accident."""
    ev = "\n".join(str(i) for i in range(2, 300))
    assert mail4.unmatched_numbers("about 0.37 of them", ev) == ["0.37"]


def test_a_bare_integer_is_never_derived(mail4):
    """Arch 01M9VMJC8E: 3 from 6/2 would hide an invented count."""
    ev = "rows 880\nruns 40\nshards 15\ncases 50\n"
    assert mail4.unmatched_numbers("880 rows over 40 runs, so 22 failed", ev) == ["22"]  # 880/40
    assert mail4.unmatched_numbers("15 shards of 50 cases: 30 failed", ev) == ["30"]  # 100*15/50


def test_a_percent_and_a_decimal_derive_their_own_way(mail4):
    ev = "hits 10\nall 30\n"
    assert mail4.unmatched_numbers("10 of 30 (33%, 0.33)", ev) == []
    assert mail4.unmatched_numbers("10 of 30 (0.33%)", ev) == ["0.33"]
    assert mail4.unmatched_numbers("10 of 30 (33.0)", ev) == ["33.0"]


# Numbers trial week two (CIO 12-21; Arch 01MACXJYFF): three more names and one computed figure.
def test_a_model_version_next_to_a_model_name_is_a_name(mail4):
    body = "Sonnet 4.6 and Haiku 5.5 on 12 calls; gpt-4.1 too; 4.6 alone is a number."
    assert mail4.body_numbers(body) == ["12", "4.6"]


def test_an_id_of_ten_or_more_digits_is_not_a_count(mail4):
    body = "comment 7723211607, run 49570280450; 123456789 rows."
    assert mail4.body_numbers(body) == ["123456789"]


def test_a_dollar_figure_is_priced_from_evidence_price_and_body_count(mail4):
    ev = "calls 108\nprice per call 0.012\n"
    # 108 x 0.012 = 1.296: $1.296 and $1.30 (at the decimals written) follow, $1.40 doesn't.
    assert mail4.unmatched_numbers("108 calls: $1.296, about $1.30, not $1.40", ev) == ["1.40"]
    assert mail4.unmatched_numbers("108 calls, about $1.3", ev) == []


def test_a_dollar_figure_needs_its_count_in_the_body_and_the_evidence(mail4):
    """A large price table can't vouch for a figure by accident."""
    ev = "calls 108\nprice per call 0.012\n"
    assert mail4.unmatched_numbers("it cost $1.3", ev) == ["1.3"]  # count not in the body
    assert mail4.unmatched_numbers("108 calls, $1.3", "price 0.012\n") == ["108", "1.3"]


def test_a_priced_figure_needs_the_dollar_sign(mail4):
    """Only money is a price times a count; a bare 1.3 stays a typed number."""
    ev = "calls 108\nprice per call 0.012\n"
    assert mail4.unmatched_numbers("108 calls, 1.3 each", ev) == ["1.3"]


def test_each_priced_acceptance_is_recorded(mail4):
    """Arch 01MACYAD7T: any evidence number may be the factor, so each acceptance is logged."""
    ev = "calls 108\nprice per call 0.012\n"
    priced = []
    assert mail4.unmatched_numbers("108 calls: about $1.30", ev, priced) == []
    assert priced == ["1.30=0.012x108"]


def test_send_writes_the_priced_acceptances(mail4, sender, monkeypatch, tmp_path):
    monkeypatch.setattr(mail4, "git_state_problems", lambda text: ([], []))
    ev = tmp_path / "ev.txt"
    ev.write_text("calls 108\nprice per call 0.012\n")
    rc, text = sender("108 calls: about $1.30.", evidence=[str(ev)])
    assert rc == 0
    assert "  priced:\n  - 1.30=0.012x108\n" in text
