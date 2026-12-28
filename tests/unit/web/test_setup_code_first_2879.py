"""Issue 2879: a self-hosted copy asks for the invite code first, and the first screen
says what to have in hand.

Concept: nothing a person needs in order to finish setup is first mentioned at the
screen that stops them.

Found in a live sitting: a second person on a self-hosted copy passed the system check
and a key check before being asked for an invite code. CXO's ruling on the issue, and
its amendment: a self-hosted page that will ask for a code asks for it on a screen
before step 1 (the progress bar unchanged), with the same check hosted uses, which
spends nothing; the first screen on every path names what the person needs; Connect
Your AI says why a later account needs its own key. HOST's conditions (mail
01MAX9BF8Q8JJR13WJX65TKR2D): the "already has an account" fact is a boolean, read on a
self-hosted copy only, absent on a failed read, and rides in the page's own context.

Layer: the template rendered with Jinja, the wizard script read as text, and the two
server functions called directly with the database replaced. No browser runs here; the
served read is Web's.
"""

import re
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from jinja2 import Environment, FileSystemLoader

REPO_ROOT = Path(__file__).resolve().parents[3]

BOTH = (
    "Before you start, have two things ready: your invite code, and a key of your own "
    "for your AI provider. Each account uses its own key."
)
# CXO (mail 01MAXG5H9MD1H8746WZWSTHK70): on a self-hosted copy the person may have to
# make the code, so it is "an invite code" there and "your invite code" on hosted.
BOTH_SELF_HOST = BOTH.replace("your invite code", "an invite code")
KEY_ONLY = (
    "Before you start, have a key from your AI provider ready. Setup asks for it right "
    "after this check."
)
LATER_ACCOUNT = (
    "This copy already has an account, and each account uses its own key. Paste yours below."
)
SELF_HOST_HELP = (
    "On your own copy, you make your own code. Step 8 of the self-host guide "
    "(docs/installation/self-host-guide.md in the Piper Morgan repository) shows the "
    "one command."
)


def _render(**context) -> str:
    env = Environment(loader=FileSystemLoader(str(REPO_ROOT / "templates")))
    return env.get_template("setup.html").render(asset_v="t", **context)


def _panel(html: str, step: int) -> str:
    """One step's panel, from its opening tag to the next panel's."""
    start = html.index(f'<div id="step-{step}"')
    nxt = html.find('<div id="step-', start + 1)
    return html[start : nxt if nxt != -1 else len(html)]


def _first_panel(html: str) -> str:
    return html[html.index('class="setup-step') :].split('class="setup-step', 2)[1]


# --- the self-hosted page that asks for a code ----------------------------------


def test_self_host_asks_for_the_code_before_step_1():
    """Fails before the change: the first panel was System Requirements."""
    html = _render(hosted=False, owner_first_open=False)
    first = _first_panel(html)

    assert "<h2>Your invite code</h2>" in first
    assert 'id="invite-token-first"' in first
    assert 'id="next-0"' in first
    assert html.index('id="step-0"') < html.index('id="step-1"')


def test_only_the_code_screen_starts_active():
    html = _render(hosted=False, owner_first_open=False)

    assert '<div id="step-0" class="setup-step active">' in html
    assert '<div id="step-1" class="setup-step">' in html


def test_the_progress_bar_is_unchanged():
    """CXO: the code screen is not a numbered step."""
    html = _render(hosted=False, owner_first_open=False)

    assert len(re.findall(r'class="step[^"]*" data-step="\d"', html)) == 5
    assert "1. System" in html and "1. Invite" not in html


def test_the_code_is_asked_once_and_carried_hidden():
    """Fails before the change: step 3 held a visible field."""
    html = _render(hosted=False, owner_first_open=False)

    assert html.count('name="invite_token_first"') == 1
    assert '<input type="hidden" id="invite-token" name="invite_token" />' in _panel(html, 3)
    assert 'for="invite-token"' not in html


def test_the_self_host_help_moved_to_the_code_screen():
    html = _render(hosted=False, owner_first_open=False)

    assert SELF_HOST_HELP in _panel(html, 0)
    assert html.count(SELF_HOST_HELP) == 1


# --- one invite screen for both paths (Arch) -------------------------------------


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<!--.*?-->", "", text, flags=re.S)).strip()


def test_the_invite_fields_are_written_once_in_the_template():
    """Arch (mail 01MAXAXT5MX7BJMCW3VCFZHBZV): one block rendered in both places, so
    the fields and the check cannot drift apart."""
    source = (REPO_ROOT / "templates/setup.html").read_text()

    assert source.count('id="invite-token-first"') == 1
    assert source.count("{% call invite_screen(") == 2


def test_hosted_step_1_is_as_before_plus_the_one_line():
    panel = _flat(_panel(_render(hosted=True), 1))

    assert panel == (
        '<div id="step-1" class="setup-step active"> <h2>Your invite code</h2> '
        f'<p id="before-you-start">{BOTH}</p> '
        '<div class="form-group"> <label for="invite-token-first">Invite code</label> '
        '<input type="text" id="invite-token-first" name="invite_token_first" required '
        'autocomplete="off" placeholder="From your invitation" /> '
        "<small>Piper is invite-only while it's in private beta. Paste the code you "
        "received.</small> </div> "
        '<button id="next-1" class="auth-button">Continue</button> </div>'
    )


def test_the_two_screens_differ_only_in_ids_placeholder_and_help():
    hosted = _flat(_panel(_render(hosted=True), 1))
    self_host = _flat(_panel(_render(hosted=False, owner_first_open=False), 0))

    same = (
        self_host.replace('id="step-0"', 'id="step-1"')
        .replace('id="next-0"', 'id="next-1"')
        .replace('placeholder="Your invite code"', 'placeholder="From your invitation"')
        .replace(SELF_HOST_HELP, "Paste the code you received.")
        .replace("ready: an invite code,", "ready: your invite code,")
    )
    assert same == hosted


def test_the_text_is_not_escaped_under_the_apps_escaping():
    """The served page escapes values; the help text is template text, not a value."""
    env = Environment(loader=FileSystemLoader(str(REPO_ROOT / "templates")), autoescape=True)
    html = env.get_template("setup.html").render(asset_v="t", hosted=False)

    assert "Piper is invite-only while it's in private beta. On your own copy" in html
    assert "&#39;" not in _panel(html, 0)


# --- what to have in hand, on the first screen of each path ----------------------


def test_the_self_host_code_screen_names_the_code_and_the_key():
    html = _render(hosted=False, owner_first_open=False)

    assert BOTH_SELF_HOST in _panel(html, 0)
    assert BOTH not in html
    assert KEY_ONLY not in html


def test_hosted_names_the_code_and_the_key():
    html = _render(hosted=True)

    assert BOTH in _first_panel(html)
    assert BOTH_SELF_HOST not in html
    assert KEY_ONLY not in html
    assert 'id="step-0"' not in html


def test_the_owners_first_account_names_the_key_only():
    """Issue 2474's path opens on the system check and is never asked for a code."""
    html = _render(hosted=False, owner_first_open=True)
    first = _first_panel(html)

    assert "<h2>System Requirements</h2>" in first
    assert KEY_ONLY in first
    assert BOTH not in html and BOTH_SELF_HOST not in html
    assert 'id="step-0"' not in html and 'id="invite-token-first"' not in html
    assert '<div id="step-1" class="setup-step active">' in html


@pytest.mark.parametrize(
    "context",
    [
        {"hosted": True},
        {"hosted": False, "owner_first_open": False},
        {"hosted": False, "owner_first_open": True},
    ],
)
def test_every_path_shows_exactly_one_before_you_start_line(context):
    assert _render(**context).count('id="before-you-start"') == 1


# --- why a later account needs its own key ---------------------------------------


def test_connect_your_ai_says_so_when_the_copy_has_an_account():
    html = _render(hosted=False, owner_first_open=False, copy_has_an_account=True)

    assert LATER_ACCOUNT in _panel(html, 2)


@pytest.mark.parametrize(
    "context",
    [
        {"hosted": False, "owner_first_open": False},
        {"hosted": False, "owner_first_open": False, "copy_has_an_account": False},
        {"hosted": False, "owner_first_open": True},
        # HOST: never on a hosted copy, whatever the page is told.
        {"hosted": True, "copy_has_an_account": True},
    ],
)
def test_no_line_otherwise(context):
    assert LATER_ACCOUNT not in _render(**context)


# --- the read behind that line (HOST's conditions) -------------------------------


def _database(row=None, error=None):
    session = MagicMock()
    result = MagicMock()
    result.first.return_value = row
    session.execute = AsyncMock(return_value=result, side_effect=error)

    @asynccontextmanager
    async def scope():
        yield session

    return session, scope


@pytest.mark.asyncio
async def test_the_read_is_a_boolean_from_one_row():
    from web.api.routes import setup

    session, scope = _database(row=(1,))
    with (
        patch.object(setup, "wizard_is_hosted", return_value=False),
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scope),
    ):
        assert await setup.self_host_copy_has_an_account() is True

    assert str(session.execute.await_args.args[0]) == "SELECT 1 FROM users LIMIT 1"


@pytest.mark.asyncio
async def test_an_empty_copy_reads_false():
    from web.api.routes import setup

    _, scope = _database(row=None)
    with (
        patch.object(setup, "wizard_is_hosted", return_value=False),
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scope),
    ):
        assert await setup.self_host_copy_has_an_account() is False


@pytest.mark.asyncio
async def test_a_hosted_copy_is_never_read():
    from web.api.routes import setup

    session, scope = _database(row=(1,))
    with (
        patch.object(setup, "wizard_is_hosted", return_value=True),
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scope),
    ):
        assert await setup.self_host_copy_has_an_account() is False

    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_failed_read_is_false_and_logs_the_error_type_only():
    from web.api.routes import setup

    _, scope = _database(error=RuntimeError("password=hunter2 host=db"))
    with (
        patch.object(setup, "wizard_is_hosted", return_value=False),
        patch.object(setup.AsyncSessionFactory, "session_scope_no_autocommit", scope),
        patch.object(setup, "logger") as log,
    ):
        assert await setup.self_host_copy_has_an_account() is False

    log.warning.assert_called_once_with("setup_page_account_read_failed", error="RuntimeError")


@pytest.mark.asyncio
async def test_the_page_gets_the_boolean_in_its_own_context():
    from web.api.routes.ui import setup_page

    tpl = MagicMock()
    with (
        patch("web.api.routes.ui._get_templates", return_value=tpl),
        patch("web.api.routes.ui.wizard_is_hosted", return_value=False),
        patch("web.api.routes.ui.owner_first_signup_is_open", AsyncMock(return_value=False)),
        patch("web.api.routes.ui.self_host_copy_has_an_account", AsyncMock(return_value=True)),
    ):
        await setup_page(MagicMock())

    assert tpl.TemplateResponse.call_args.args[1]["copy_has_an_account"] is True


def test_no_new_setup_route():
    """HOST: the fact is not an endpoint a script can poll, and the code screen uses
    the check route that already exists."""
    from web.api.routes import setup

    paths = {route.path for route in setup.router.routes}
    assert not any("account" in path and "exist" in path for path in paths)
    assert any(path.endswith("/check-invite") for path in paths)


# --- the wizard script -----------------------------------------------------------


def _script() -> str:
    return (REPO_ROOT / "web/static/js/setup.js").read_text()


def test_the_code_screen_uses_the_check_that_spends_nothing():
    js = _script()

    assert "codeFirstBtn.addEventListener('click', continueFromInviteStep)" in js
    assert js.count("/api/v1/setup/check-invite") == 1


def test_a_good_code_moves_on_to_the_system_check_not_past_it():
    js = _script()
    body = js[js.index("async function continueFromInviteStep") :]
    body = body[: body.index("document.getElementById('next-1').addEventListener")]

    carried = body.index("document.getElementById('invite-token').value = code")
    to_system = body.index("showStep(1)")
    assert body.index("fetch('/api/v1/setup/check-invite'") < carried < to_system
    assert body.index("if (codeFirst)", carried) < to_system < body.index("showStep(2)")


def test_the_code_is_not_kept_anywhere_but_the_form():
    """HOST: no new store. The script puts the code in the hidden field only."""
    js = _script()

    assert "sessionStorage" not in js and "localStorage" not in js
    assert "document.cookie" not in js
