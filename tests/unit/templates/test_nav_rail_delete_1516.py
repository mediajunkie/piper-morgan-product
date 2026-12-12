"""Issue 1516 (with 2622): a person can reach delete from the nav rail.

Before this the rail rendered bare titles and the delete route had no control on any page
(home's old renderer, with its buttons, was removed on 2026-08-08 in 1522 step 1).

LAYER: source of the served scripts, stylesheet and shell template, plus one Jinja render of
the shell's script tags. No browser ran and no script executed here. The button's behaviour
(asks first, deletes only on a yes, what a failure shows) runs in jsdom in
``tests/frontend/unit/rail-chat-delete-1516.test.js``. The served click on beta is Web's.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
JS = ROOT / "web" / "static" / "js"

# CXO's dialog (mail 01M9JM1TTZ, confirmed 01M9KM36KR), whole.
CXO_DIALOG = (
    "Delete this conversation for good? Its messages are removed and can't be brought back. "
    "Anything Piper made for you in it, such as a saved document, stays in your documents."
)


@pytest.fixture
def nav_js() -> str:
    return (JS / "nav.js").read_text()


@pytest.fixture
def delete_js() -> str:
    return (JS / "rail-chat-delete.js").read_text()


def _constant(source: str, name: str) -> str:
    """The value of a ``const NAME = '...' + '...';`` string constant, pieces joined."""
    match = re.search(rf"const {name} =(.*?);\n", source, re.S)
    assert match, name
    pieces = re.findall(r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)\"""", match.group(1))
    return "".join(a or b for a, b in pieces).replace("\\'", "'")


def test_the_dialog_is_cxos_sentence_whole(delete_js):
    said = (
        _constant(delete_js, "RAIL_DELETE_TITLE")
        + " "
        + _constant(delete_js, "RAIL_DELETE_MESSAGE")
    )
    assert said == CXO_DIALOG


def test_the_delete_calls_the_one_route_that_purges(delete_js):
    assert "'/api/v1/conversations/' + encodeURIComponent(conversation.id)" in delete_js
    assert "method: 'DELETE'" in delete_js
    assert delete_js.count("fetch(") == 1


def test_it_asks_before_it_calls(delete_js):
    body = delete_js.split("async function deleteRailConversation", 1)[1]
    assert body.index("Dialog.confirm(") < body.index("fetch(")
    assert "if (!yes) return 'cancelled';" in body


def test_it_uses_the_dialog_form_that_needs_no_partial(delete_js):
    """``Dialog.confirm`` with ``onConfirm`` renders through the #confirmation-dialog partial,
    which most pages carrying the rail do not include. The promise form builds its own."""
    call = delete_js.split("Dialog.confirm({", 1)[1].split("})", 1)[0]
    assert "onConfirm" not in call


def test_a_title_is_never_written_as_markup(delete_js, nav_js):
    assert "innerHTML" not in delete_js
    row = nav_js.split("function buildRailChatRow", 1)[1].split("function loadRailChats", 1)[0]
    assert "innerHTML" not in row
    assert "a.textContent = c.title" in row


def test_every_listed_row_gets_the_button_and_the_synthesized_row_does_not(nav_js):
    assert "railChats.appendChild(buildRailChatRow(c, activeConvId, true));" in nav_js
    assert (
        "buildRailChatRow({ id: activeConvId, title: 'Current chat' }, activeConvId, false)"
        in nav_js
    )
    assert "row.appendChild(buildRailDeleteButton(c, onRailChatDeleted));" in nav_js


def test_deleting_the_open_conversation_starts_a_fresh_one(nav_js):
    handler = nav_js.split("function onRailChatDeleted", 1)[1].split("function ", 1)[0]
    assert "window.location.href = '/?new=1'" in handler
    assert "loadRailChats()" in handler


def test_an_emptied_list_shows_the_placeholder_again(nav_js):
    loader = nav_js.split("function loadRailChats", 1)[1]
    assert "empty.textContent = 'No conversations yet.'" in loader


def test_the_shell_serves_the_script_on_every_page_with_the_rail():
    shell = (ROOT / "templates" / "layouts" / "app_shell.html").read_text()
    assert (
        shell.count('<script src="/static/js/rail-chat-delete.js?v={{ asset_v }}"></script>') == 1
    )
    assert shell.index("/static/js/dialog.js") < shell.index("/static/js/rail-chat-delete.js")
    assert "{% include 'components/nav_rail.html' %}" in shell


def test_the_button_is_reachable_by_keyboard_and_by_touch():
    css = (ROOT / "web" / "static" / "css" / "nav-rail.css").read_text()
    assert ".nav-rail-chat-row:focus-within .nav-rail-chat-delete { opacity: 1; }" in css
    touch = css.split("@media (hover: none)", 1)[1].split("}\n}", 1)[0]
    assert "opacity: 1" in touch
    assert "width: 2.75rem" in touch and "height: 2.75rem" in touch  # 44px


def test_a_failed_delete_is_shown_without_the_toast_partial(delete_js):
    """A toast needs ``components/toast.html`` on the page, and 12 of the 36 pages that carry
    the rail do not include it: there a failure would show nothing. ``Dialog.alert`` builds
    its own element."""
    assert "Dialog.alert({ title: title, message: message })" in delete_js
    assert "Toast" not in delete_js.replace("A toast needs the toast partial", "")


def test_the_open_chats_cached_transcript_goes_only_with_the_open_conversation(delete_js):
    """``piper_chat_history`` is the open chat's cache (chat.js). Arch's read of 1516."""
    assert delete_js.count("piper_chat_history'") == 1
    assert "if (wasCurrent) localStorage.removeItem('piper_chat_history');" in delete_js
