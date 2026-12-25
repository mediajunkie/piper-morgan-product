"""Issue 2831: a real key whose random body happens to spell "test" or "demo" is accepted.

``KeyLeakDetector`` refused a key when its lower-cased text held any weak pattern as a
substring. A provider key's body is a long random run, and four characters of it spell
"test" or "demo", in some mix of case, about twice in 10,000 keys. Found 2026-12-25 when
a random test key drew one (main's Tests run 51736468619).

Ruling (Arch, with HOST's read, 2026-12-25): the two short words refuse a key only as a
whole token, with the start or end of the key, ``-`` or ``_`` on both sides. The other
eight patterns stay substring matches. The known-test-key digests and the "obviously
fake" checks are unchanged. No key text is printed. No outbound call is added.

LAYER: ``KeyLeakDetector`` and the real ``APIKeyValidator`` called directly, and setup's
``saved_key_would_be_refused``; no provider is called and nothing is stored.
DENOMINATOR: both short words in six spellings inside a random body (accepted); seven
placeholder shapes with a short word set off (refused), Arch's row among them; all eight
long patterns inside a random body (refused); the pattern list split two and eight; the
refusal line never holds the key; setup's check agrees with the validator on one key of
each kind.
"""

import pytest

from services.security.api_key_validator import APIKeyValidator
from services.security.key_leak_detector import WHOLE_TOKEN_WEAK_PATTERNS, KeyLeakDetector
from tests.utils.made_up_credentials import body, joined

# Made-up halves of an Anthropic-shaped body: base62, so neither holds "-" or "_".
BEFORE = body("2831: the made-up run before the word", 45)
AFTER = body("2831: the made-up run after the word", 46)

LONG_PATTERNS = (
    "example",
    "sample",
    "placeholder",
    "your-key",
    "replace",
    "1234567890",
    "abcdefgh",
    "qwertyui",
)


def _key(middle: str) -> str:
    """An Anthropic-shaped made-up key with ``middle`` inside its body."""
    return joined("sk", "-ant-", "api03-", BEFORE, middle, AFTER)


SET_OFF = {
    "the word between two hyphens in a long body (Arch's row)": _key("-test-"),
    "the word between two underscores, upper case": _key("_DEMO_"),
    "a hyphen before and an underscore after": _key("-Test_"),
    "the word as the whole body": joined("sk", "-ant-", "api03-", "demo"),
    "the word right after a short prefix": joined("sk", "-", "test", "-", body("2831 tail", 24)),
    "the word at the very end": joined("sk", "-", body("2831 head", 24), "_", "test"),
    "the word at the very start": joined("demo", "_", body("2831 after a leading word", 24)),
}


@pytest.fixture
def detector():
    return KeyLeakDetector()


def test_the_two_made_up_halves_hold_no_delimiter_and_no_pattern(detector):
    """The rows below prove something only if the body around the word is clean."""
    for half in (BEFORE, AFTER):
        assert "-" not in half and "_" not in half
        assert not any(pattern in half.lower() for pattern in detector.weak_patterns)


@pytest.mark.asyncio
@pytest.mark.parametrize("word", ["test", "demo", "TeSt", "dEmO", "TEST", "Demo"])
async def test_a_short_word_inside_a_random_body_does_not_refuse_the_key(detector, word):
    key = _key(word)
    assert word.lower() in key.lower()

    leak = await detector.check_key_leaked(key, "anthropic")
    assert leak.leaked is False
    assert leak.confidence == 0.0  # the honest "not checked" answer, as for any good key

    report = await APIKeyValidator().validate_api_key("anthropic", key)
    assert report.format_valid is True
    assert report.strength_acceptable is True
    assert report.overall_valid is True


@pytest.mark.asyncio
@pytest.mark.parametrize("shape", sorted(SET_OFF))
async def test_a_short_word_set_off_as_a_token_still_refuses_the_key(detector, shape):
    key = SET_OFF[shape]

    leak = await detector.check_key_leaked(key)
    assert leak.leaked is True
    assert leak.source == "Weak pattern detection"
    assert leak.severity == "critical"
    assert leak.confidence >= 0.9
    assert key not in leak.recommendation  # the line names the pattern, never the key

    report = await APIKeyValidator().validate_api_key("anthropic", key)
    assert report.overall_valid is False


@pytest.mark.asyncio
@pytest.mark.parametrize("pattern", LONG_PATTERNS)
async def test_a_long_pattern_anywhere_in_the_body_still_refuses_the_key(detector, pattern):
    key = _key(pattern)

    leak = await detector.check_key_leaked(key)
    assert leak.leaked is True
    assert leak.source == "Weak pattern detection"
    assert pattern in leak.recommendation
    assert key not in leak.recommendation


def test_the_list_is_two_whole_token_words_and_eight_substring_patterns(detector):
    """A pattern added to the list is a substring match unless it is named here, so a
    new short word cannot bring the chance refusals back unseen."""
    assert WHOLE_TOKEN_WEAK_PATTERNS == ("test", "demo")
    assert set(WHOLE_TOKEN_WEAK_PATTERNS) <= set(detector.weak_patterns)
    assert sorted(set(detector.weak_patterns) - set(WHOLE_TOKEN_WEAK_PATTERNS)) == sorted(
        LONG_PATTERNS
    )
    assert all(len(pattern) >= 6 for pattern in LONG_PATTERNS)


@pytest.mark.asyncio
async def test_setups_saved_key_check_agrees_with_the_validator_on_both_kinds():
    """Issue 2538's pin, on this issue's two kinds of key: what setup says about a saved
    key is what the validator (and so ``store_user_key``) says."""
    from web.api.routes import setup

    inside, set_off = _key("TeSt"), _key("-test-")
    assert await setup.saved_key_would_be_refused("anthropic", inside) is False
    assert await setup.saved_key_would_be_refused("anthropic", set_off) is True
    for key in (inside, set_off):
        report = await APIKeyValidator().validate_api_key("anthropic", key)
        assert (not report.overall_valid) is await setup.saved_key_would_be_refused(
            "anthropic", key
        )
