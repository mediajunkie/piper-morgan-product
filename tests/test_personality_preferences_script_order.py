"""Regression test for issue #2930: script load order in personality-preferences.html."""

from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"


def test_personality_preferences_loads_helpers_before_inline_init():
    html = (TEMPLATE_DIR / "personality-preferences.html").read_text(encoding="utf-8")
    for helper in ("keyboard-shortcuts.js", "form-validation.js"):
        src_pos = html.index(f'/static/js/{helper}')
        for call in ("KeyboardShortcuts.init(", "FormValidation.init("):
            assert src_pos < html.index(call), f"{helper} must load before {call}"


def test_no_template_calls_init_before_loading_helper_script():
    for path in sorted(TEMPLATE_DIR.rglob("*.html")):
        html = path.read_text(encoding="utf-8")
        if "KeyboardShortcuts.init(" in html and "keyboard-shortcuts.js" in html:
            assert html.index("keyboard-shortcuts.js") < html.index("KeyboardShortcuts.init("), path
        if "FormValidation.init(" in html and "form-validation.js" in html:
            assert html.index("form-validation.js") < html.index("FormValidation.init("), path
