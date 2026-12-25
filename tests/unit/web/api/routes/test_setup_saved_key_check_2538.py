"""Issue 2538: setup never says it is using a saved key that the account copy will refuse.

Found 2026-12-05 in the re-run for issue 2519. A key saved at the terminal that fails the
app's format and strength check went through setup like this: "Use saved key" answered
``Using the Anthropic key you already saved.``; setup completed; the copy into the first
account's own row was refused by ``store_user_key``'s check, with only a warning in the log;
and the first chat turn told the person to add a key.

Arch's shape (2026-12-05), CXO's words:
(a) the check that says "Using…" asks what the copy will ask. A key that fails gets
    ``The key you saved doesn't look like an Anthropic key, so I haven't used it. Run
    local_key_setup.py again to replace it.`` and setup stops there;
(b) a copy that fails for any other reason is a result: the setup-complete reply says
    ``Setup is complete, but your saved key wasn't added to your account. Add it in
    Settings → LLM API Keys.`` and never that the saved key is in use.

LAYER: the two setup routes and the copy function called directly, the keychain replaced by
a stand-in; the real ``APIKeyValidator`` (no provider is called). Source pins where the claim
is about which check runs.
DENOMINATOR: a format-failing key on both routes and both LLM providers; a well-formed key;
no saved key; the two lines word for word; no value in any line; the copy's three outcomes
(copied, held, failed); the setup-complete line chosen by the copy's result.
"""

import inspect
from unittest.mock import MagicMock, patch

import pytest

from tests.utils.made_up_credentials import GOOD_ANTHROPIC_KEY
from web.api.routes import setup

BAD = "not-a-real-key"
# A fixed made-up key that passes the real validator (checked by
# tests/unit/utils/test_made_up_credentials.py). It was a random draw until 2026-12-25:
# a random body spells one of the validator's weak patterns ("test", "demo") roughly
# once in several thousand draws, and such a draw failed three tests here in one run on main.
WELL_FORMED = GOOD_ANTHROPIC_KEY
KEYCHAIN = "services.infrastructure.keychain_service.KeychainService"


def _keychain(value):
    stand_in = MagicMock()
    stand_in.get_api_key.return_value = value
    return patch(KEYCHAIN, return_value=stand_in)


@pytest.fixture(autouse=True)
def a_local_first_account(monkeypatch):
    monkeypatch.setattr("services.infrastructure.deployment.is_hosted_deployment", lambda: False)

    async def _no_other_account(principal):
        return False

    monkeypatch.setattr(setup, "_another_account_completed_setup", _no_other_account)


# ── (a) the check that says "Using…" checks what the copy will check ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "provider,line",
    [
        (
            "anthropic",
            "The key you saved doesn't look like an Anthropic key, so I haven't used it. "
            "Run local_key_setup.py again to replace it.",
        ),
        (
            "openai",
            "The key you saved doesn't look like an OpenAI key, so I haven't used it. "
            "Run local_key_setup.py again to replace it.",
        ),
    ],
)
async def test_a_format_failing_saved_key_is_never_said_to_be_in_use(provider, line):
    with _keychain(BAD):
        used = await setup.use_keychain(setup.KeychainUseRequest(provider=provider))
        checked = await setup.check_keychain(provider)
    assert used.success is False and used.valid is False
    assert used.message == line
    assert "Using" not in used.message
    assert checked.exists is False  # the page offers no "Use saved key" for it
    assert checked.message == line
    for message in (used.message, checked.message):
        assert BAD not in message  # no value is printed


@pytest.mark.asyncio
async def test_a_well_formed_saved_key_is_offered_and_used_as_before():
    with _keychain(WELL_FORMED):
        used = await setup.use_keychain(setup.KeychainUseRequest(provider="anthropic"))
        checked = await setup.check_keychain("anthropic")
    assert used.success is True and used.valid is True
    assert used.message == "Using the Anthropic key you already saved."
    assert checked.exists is True
    assert checked.message == "A saved Anthropic key was found."
    assert WELL_FORMED not in used.message and WELL_FORMED not in checked.message


@pytest.mark.asyncio
async def test_no_saved_key_is_unchanged():
    with _keychain(None):
        used = await setup.use_keychain(setup.KeychainUseRequest(provider="anthropic"))
        checked = await setup.check_keychain("anthropic")
    assert used.success is False and checked.exists is False
    assert used.message == setup.saved_key_not_found_message("anthropic")


@pytest.mark.asyncio
async def test_the_check_is_the_one_the_copy_applies():
    """Same validator, same field: what ``store_user_key`` raises on is what this refuses."""
    from services.security import user_api_key_service
    from services.security.api_key_validator import APIKeyValidator

    assert await setup.saved_key_would_be_refused("anthropic", BAD) is True
    assert await setup.saved_key_would_be_refused("anthropic", WELL_FORMED) is False
    for key in (BAD, WELL_FORMED):
        report = await APIKeyValidator().validate_api_key("anthropic", key)
        assert (not report.overall_valid) is await setup.saved_key_would_be_refused(
            "anthropic", key
        )
    helper = inspect.getsource(setup.saved_key_would_be_refused)
    store = inspect.getsource(user_api_key_service.UserAPIKeyService.store_user_key)
    assert "APIKeyValidator" in helper and "overall_valid" in helper
    assert "validate_api_key(provider, api_key)" in store and "overall_valid" in store


@pytest.mark.asyncio
@pytest.mark.parametrize("key", [BAD, WELL_FORMED], ids=["a failing key", "a passing key"])
async def test_the_saved_key_check_makes_no_outbound_call(key, monkeypatch):
    """Arch's pin, HOST's condition of landing (2026-12-05). ``validate_api_key`` also runs
    ``KeyLeakDetector.check_key_leaked``, which today does local checks only. If a
    leak-database lookup is ever wired there (#932), this check would start sending
    key-derived data out from both setup routes without anyone touching setup."""
    import socket

    why = (
        "saved_key_would_be_refused opened a network connection. It runs on the setup "
        "routes with the key saved at the terminal. If #932 (a leak-database lookup in "
        "KeyLeakDetector) has been wired, decide this path on purpose with HOST: the "
        "setup check must not send key-derived data to a third party."
    )
    attempts = []

    def refuse(*args, **kwargs):
        attempts.append(args[1:] or args)
        raise AssertionError(why)

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    refused = await setup.saved_key_would_be_refused("anthropic", key)
    assert refused is (key == BAD)
    assert attempts == [], why


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["notion", "gemini"])
async def test_a_provider_the_copy_never_applies_to_is_not_judged(provider):
    """The copy takes ``saved_key_provider``, which accepts only the providers a reply can
    be served on (#2368). A saved Notion or Gemini key is never copied, so this check
    does not judge it and those routes answer as they did before 2538."""
    from services.llm.request_key import PER_REQUEST_CLIENT_PROVIDERS

    assert provider not in PER_REQUEST_CLIENT_PROVIDERS
    assert {"anthropic", "openai"} <= set(PER_REQUEST_CLIENT_PROVIDERS)
    assert await setup.saved_key_would_be_refused(provider, BAD) is False
    with _keychain(BAD):
        checked = await setup.check_keychain(provider)
        used = await setup.use_keychain(setup.KeychainUseRequest(provider=provider))
    assert checked.exists is True
    assert used.success is True and "doesn't look like" not in used.message


def test_both_routes_ask_before_they_answer():
    for route in (setup.use_keychain, setup.check_keychain):
        src = inspect.getsource(route)
        assert "saved_key_would_be_refused(" in src
    use = inspect.getsource(setup.use_keychain)
    assert use.index("saved_key_would_be_refused(") < use.index("you already saved")


# ── the words ──


def test_the_two_lines_are_cxos_and_carry_no_value():
    assert setup.SAVED_KEY_FAILS_FORMAT_LINE == (
        "The key you saved doesn't look like {a_provider} key, so I haven't used it. "
        "Run local_key_setup.py again to replace it."
    )
    assert setup.SETUP_COMPLETE_KEY_NOT_ADDED_LINE == (
        "Setup is complete, but your saved key wasn't added to your account. "
        "Add it in Settings → LLM API Keys."
    )
    assert setup.SETUP_COMPLETE_LINE == "Setup complete! You're signed in."
    assert setup.SAVED_KEY_FAILS_FORMAT_LINE.count("{") == 1  # the provider's name only
    assert "{" not in setup.SETUP_COMPLETE_KEY_NOT_ADDED_LINE
    for line in (setup.SETUP_COMPLETE_KEY_NOT_ADDED_LINE,):
        assert "in use" not in line and "Using" not in line


@pytest.mark.parametrize(
    "provider,phrase",
    [("anthropic", "an Anthropic key"), ("openai", "an OpenAI key"), ("gemini", "a Gemini key")],
)
def test_the_article_fits_the_provider(provider, phrase):
    assert phrase in setup.saved_key_fails_format_message(provider)


# ── (b) a copy that fails is a result ──


def test_the_copy_reports_a_failure_apart_from_held_and_nothing_to_copy():
    src = inspect.getsource(setup._copy_saved_key_for_first_account)
    assert src.count("return None, False") >= 5  # no field, hosted, pasted, later account, …
    assert "return None, True" in src  # the store raised
    assert "return provider, False" in src
    assert "\n        return None\n" not in src and "\n    return provider\n" not in src
    # The log line stays, and still carries no key text.
    assert 'logger.warning("saved_key_copy_failed"' in src


def test_the_setup_complete_line_follows_the_copys_result():
    src = inspect.getsource(setup.complete_setup)
    assert (
        "copied_provider, saved_key_copy_failed = await _copy_saved_key_for_first_account(" in src
    )
    assert "saved_key_copy_failed = False" in src  # defined on every path
    assert (
        "SETUP_COMPLETE_KEY_NOT_ADDED_LINE if saved_key_copy_failed else SETUP_COMPLETE_LINE" in src
    )
    assert "Setup complete! You're signed in." not in src  # only through the constant
