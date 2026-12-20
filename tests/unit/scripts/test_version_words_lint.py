"""Pins scripts/version_words_lint.py: which sentences muddle the public beta (0.9.1) and 1.0."""

import importlib.util
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "version_words_lint", Path(__file__).resolve().parents[3] / "scripts" / "version_words_lint.py"
)
lint = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(lint)


@pytest.mark.parametrize(
    "line",
    [
        # The three 12-10 sentences, verbatim from the scope proposal before 4cdc7622d9.
        "8. **The public-beta gate** (PDR-009, the PUB lane) **if xian wants the public beta inside 1.0.**",
        "2. **The public beta:** inside 1.0 (condition 8 stays), or the first release after it?",
        "Most of these are already in epic R, so the cost of a public beta inside 1.0 is sequencing.",
        "Keep the public beta as the first release after 1.0 rather than shrink the first three.",
        # The old VERSION_NUMBERING.md line.
        "- **1.0** = MVP release",
        "If you see 1.0.x: Software has reached MVP",
    ],
)
def test_flags_a_muddled_sentence(line):
    assert lint.hits_in(line)


@pytest.mark.parametrize(
    "line",
    [
        "The public beta (0.9.1) ships before 1.0.",
        "The public beta can't come after 1.0.",
        "Customer feedback comes first after 1.0, unless he puts it in.",
        "The beta (0.9.x) is the MVP.",
        "~~if xian wants the public beta inside 1.0~~ The public beta (0.9.1) has shipped.",
        'The muddle was "the public beta inside 1.0, or after it".',
        "The old text said `public beta inside 1.0`.",
    ],
)
def test_passes_a_correct_or_quoted_sentence(line):
    assert not lint.hits_in(line)


def test_marker_line_is_skipped_and_the_run_never_fails(tmp_path, capsys):
    planning = tmp_path / "docs" / "internal" / "planning"
    planning.mkdir(parents=True)
    (planning / "p.md").write_text(
        "The public beta inside 1.0 is muddled. <!-- version-words: ok -->\n"
        "Should the public beta ship inside 1.0?\n"
    )
    argv, sys.argv = sys.argv, ["version_words_lint.py", "--repo", str(tmp_path)]
    try:
        assert lint.main() == 0
    finally:
        sys.argv = argv
    out = capsys.readouterr().out
    assert "1 flagged" in out
    assert "p.md,line=2" in out
