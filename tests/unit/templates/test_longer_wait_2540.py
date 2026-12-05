"""Issue 2540: the chat page says more than "Thinking..." on a slow turn.

The behaviour (the line after 8 seconds, never on a fast turn, gone when the reply
arrives) is pinned in jsdom by ``tests/frontend/unit/longer-wait-2540.test.js``. This
file pins what that test cannot see: the rendered shell loads the script before chat.js,
chat.js arms it on the pending message, and the line can never be saved to chat history.

LAYER: the app shell template rendered with Jinja, and the two scripts read as source.
Not a browser. Served check: Web quotes the line on a slow turn; CXO judges.
"""

from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader

REPO = Path(__file__).resolve().parents[3]
LINE = "Still working. This one is taking a little longer."


@pytest.fixture(scope="module")
def shell_html():
    env = Environment(loader=FileSystemLoader(str(REPO / "templates")), autoescape=True)
    return env.from_string(
        "{% extends 'layouts/app_shell.html' %}{% block main %}m{% endblock %}"
    ).render(trust_stage=1, user={"username": "xian", "user_id": "u1", "is_admin": False})


def test_the_rendered_shell_loads_the_script_once_and_before_chat_js(shell_html):
    assert shell_html.count("/static/js/longer-wait.js") == 1
    assert shell_html.index("/static/js/longer-wait.js") < shell_html.index("/static/js/chat.js")


def test_the_script_holds_cxos_line_and_the_eight_seconds():
    src = (REPO / "web/static/js/longer-wait.js").read_text(encoding="utf-8")
    assert f"const LONGER_WAIT_LINE = '{LINE}';" in src
    assert "const LONGER_WAIT_MS = 8000;" in src
    assert "pendingEl.isConnected" in src  # a removed pending message is left alone
    assert "textContent = LONGER_WAIT_LINE" in src and "innerHTML" not in src


def test_chat_js_arms_it_on_the_pending_message_and_nowhere_else():
    src = (REPO / "web/static/js/chat.js").read_text(encoding="utf-8")
    assert src.count("armLongerWait(") == 1
    made = src.index('const thinkingDiv = appendMessage("Thinking...");')
    armed = src.index("armLongerWait(thinkingDiv)")
    assert 0 < armed - made < 400  # armed right where the pending message is made
    assert "typeof armLongerWait === 'function'" in src  # the page still works without it


def test_the_line_cannot_reach_chat_history():
    """History is written only inside appendMessage. The line is never passed to it: it
    is set on the element by the timer, and chat.js does not hold the words at all."""
    chat = (REPO / "web/static/js/chat.js").read_text(encoding="utf-8")
    source = (REPO / "web/static/js/longer-wait.js").read_text(encoding="utf-8")
    wait = "\n".join(
        line for line in source.splitlines() if not line.strip().startswith(("*", "/*", "//"))
    )
    assert "armLongerWait" in wait  # the code survived the comment filter
    assert "Still working" not in chat
    assert "appendMessage" not in wait and "saveChatHistory" not in wait
    assert "localStorage" not in wait and "sessionStorage" not in wait
