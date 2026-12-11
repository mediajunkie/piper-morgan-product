"""2617: the Learning page's four privacy switches are gone; CXO's one line stands in their place.

LAYER: a real ``template.render()`` of learning-dashboard.html, plus the route module. The switches
stored nothing (their state was constants in the page script, and Save only logged to the console and
showed "Privacy settings noted (will be persisted in Level 3)"); Arch ruled them removed, with the two
unrouted server functions behind them. CXO reads the served page.
"""

from __future__ import annotations

from jinja2 import Environment, FileSystemLoader

LINE = (
    "Piper keeps a note of what you ask it to do. It does this without being asked, and these "
    "notes don't change what Piper does yet. You can export or clear them below."
)


def _render() -> str:
    env = Environment(loader=FileSystemLoader("templates"))
    return env.get_template("learning-dashboard.html").render(request=None, user={"username": "t"})


def test_no_switch_no_save_button_no_noted_toast():
    html = _render()
    for gone in (
        'type="checkbox"',
        "toggle-switch",
        "savePrivacyBtn",
        "savePrivacySettings",
        "onPrivacyChange",
        "loadPrivacySettings",
        "Privacy settings noted",
        "Level 3",
        "sharePatterns",
        "shareAcrossUsers",
        "allowAutomation",
        "allowPredictive",
    ):
        assert gone not in html, gone


def test_cxo_line_sits_above_the_data_management_card():
    html = _render()
    assert LINE in html
    # CXO, after the served read: a heading over a sentence with no setting must not promise one.
    assert '<h2 class="card-title">Notes Piper keeps</h2>' in html
    assert "Privacy Settings" not in html
    assert html.index(LINE) < html.index("Data Management")  # "below" points at that card


def test_the_two_unrouted_privacy_functions_are_deleted():
    import web.api.routes.learning as learning

    assert not hasattr(learning, "set_privacy_settings")
    assert not hasattr(learning, "get_privacy_settings")
    assert not any("/privacy" in getattr(r, "path", "") for r in learning.router.routes)
