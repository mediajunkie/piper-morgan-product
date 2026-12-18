"""#2166 (PPM 10-24 18:36): Share is hidden on lists and projects until its repair.

No route lists shares, and the typed email resolves to nothing, so the dialog can't
succeed and its "Not shared with anyone yet" is a false absence. One flag,
``SHARING_ENABLED = false`` in permissions.js, gates every Share button and the chat
share intent. The to-do page's Share button was removed outright (issue 2707): a to-do
is shared through its list or project.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def test_the_flag_is_off():
    src = (ROOT / "web/static/js/permissions.js").read_text()
    assert re.search(r"^const SHARING_ENABLED = false;$", src, re.M)


@pytest.mark.parametrize("page,var", [("lists", "list"), ("projects", "project")])
def test_every_share_button_is_behind_the_flag(page, var):
    src = (ROOT / f"templates/{page}.html").read_text()
    assert f"if (SHARING_ENABLED && canShare({var})) {{" in src
    # no other render path for the button
    assert src.count('class="share-btn"') == 1


def test_the_todo_page_has_no_share_button_at_all():
    """Issue 2707: removed, not hidden, so turning the flag on cannot bring it back."""
    src = (ROOT / "templates/todos.html").read_text()
    assert "share-btn" not in src
    assert "SHARING_ENABLED" not in src


def test_the_chat_share_intent_checks_the_flag_first():
    src = (ROOT / "web/static/js/permission-intents.js").read_text()
    flag_at = src.index("if (!SHARING_ENABLED)")
    assert flag_at < src.index("openShareModal(resourceType")
