"""Issues 2930 and 2931: the Personality page's buttons and scripts.

2930, read on beta 8873a09f56 by Web on 2026-12-31: the page threw "KeyboardShortcuts
is not defined" on load (its inline script called the shortcuts and the form
validation before their script files had loaded, so neither started), and "Reset to
Defaults" reloaded the page before its confirmation could be read (a button in a form
submits it unless it says ``type="button"``). "Save Preferences" did not reload: it
disables itself inside the click.

2931 (CXO's ruling): the "Test Enhancement" button is removed. It showed a rewritten
sentence under "Test Passed" while the page says the settings are not used in replies.
Arch: its route goes in the same change (pinned in the route and middleware tests).

LAYER: the template file's text, and the page rendered through the real route for the
visible buttons. NOT COVERED: the scripts running in a browser; that is Web's served
read (a Reset click that leaves a readable confirmation and no reload; Ctrl/Cmd+S).
"""

import re
from pathlib import Path

from tests.unit.web.test_personality_page_says_not_used_2902 import (  # noqa: F401
    _body_without_script,
    _words,
    page_text,
)

REPO = Path(__file__).resolve().parents[3]
TEMPLATE = (REPO / "templates" / "personality-preferences.html").read_text(encoding="utf-8")
SCRIPTS = TEMPLATE.split("{% block scripts %}", 1)[1]
FORM = TEMPLATE.split('<form id="preferences-form">', 1)[1].split("</form>", 1)[0]


def _buttons(html):
    return re.findall(r"<button\b[^>]*>", html)


# --- 2930: no button in the form submits it ------------------------------------------


def test_every_button_in_the_form_says_it_is_not_a_submit_button():
    buttons = _buttons(FORM)
    assert len(buttons) >= 2
    for tag in buttons:
        assert 'type="button"' in tag, tag


def test_the_form_holds_exactly_the_save_and_reset_buttons():
    handlers = re.findall(r'<button\b[^>]*onclick="([^"]+)"', FORM)
    assert handlers == ["savePreferences()", "resetToDefaults()"]


def test_reset_still_tells_the_person_and_does_not_save():
    reset = SCRIPTS.split("function resetToDefaults()", 1)[1].split("function ", 1)[0]
    assert "ToastMessages.info('preferences_reset');" in reset
    assert "fetch(" not in reset


# --- 2930: the page's start waits for its script files -------------------------------


def test_the_shortcuts_and_the_validation_start_after_their_files_load():
    """The inline block only DEFINES the start; the call comes after every
    ``<script src>`` tag."""
    define = SCRIPTS.index("function initPreferencesPage()")
    files = [m.start() for m in re.finditer(r"<script src=", SCRIPTS)]
    call = SCRIPTS.index("document.addEventListener('DOMContentLoaded', initPreferencesPage);")
    direct = SCRIPTS.index("initPreferencesPage();")
    assert files and define < files[0]
    assert max(files) < call and max(files) < direct
    for name in ("keyboard-shortcuts.js", "form-validation.js", "toast-messages.js", "loading.js"):
        assert SCRIPTS.index(name) < call, name


def test_nothing_that_needs_a_script_file_runs_before_the_files():
    """Outside any function, the first inline block makes no call into the helper
    scripts: every such call sits inside a function body (indented past the block's
    own level)."""
    first_block = SCRIPTS.split("</script>", 1)[0]
    top_level = [line for line in first_block.splitlines() if re.match(r"^      \S", line)]
    for line in top_level:
        for name in ("KeyboardShortcuts.", "FormValidation.", "Validators.", "Loading.", "Toast"):
            assert name not in line, line
        assert not line.strip().startswith("loadPreferences("), line


def test_the_page_hands_the_shortcuts_its_save_without_a_second_listener():
    """keyboard-shortcuts.js starts itself and listens for the keys. A second
    ``init`` from the page would add a second listener and save twice."""
    start = SCRIPTS.split("function initPreferencesPage()", 1)[1].split("</script>", 1)[0]
    assert "KeyboardShortcuts.saveCallback = savePreferences;" in start
    assert "KeyboardShortcuts.init(" not in TEMPLATE
    assert "FormValidation.init('preferences-form'" in start
    assert "loadPreferences();" in start
    shortcuts = (REPO / "web/static/js/keyboard-shortcuts.js").read_text(encoding="utf-8")
    assert "document.addEventListener('DOMContentLoaded', () => KeyboardShortcuts.init());" in (
        shortcuts
    )
    assert "saveCallback: null," in shortcuts


def test_this_is_the_only_template_that_started_those_two_from_an_inline_script():
    """Issue 2930's sweep: no other template calls either init inline."""
    callers = []
    for path in sorted((REPO / "templates").rglob("*.html")):
        text = path.read_text(encoding="utf-8")
        if "KeyboardShortcuts.init(" in text or "FormValidation.init(" in text:
            callers.append(path.name)
    assert callers == ["personality-preferences.html"]


# --- 2931: the test button and its call are gone -------------------------------------


def test_the_test_enhancement_button_and_its_function_are_gone():
    for gone in ("Test Enhancement", "testPersonality", "personality/enhance", "Test Passed"):
        assert gone not in TEMPLATE, gone


def test_the_served_page_shows_two_buttons_and_no_test_button(page_text):
    """Through the real route with a real cookie, as the 2902 test renders it: the
    words a person can see, with the scripts taken out."""
    seen = _words(_body_without_script(page_text))
    assert "Save Preferences" in seen and "Reset to Defaults" in seen
    assert "Test Enhancement" not in seen
    assert len(re.findall(r"<button\b[^>]*onclick=", _body_without_script(page_text))) >= 2


# --- CXO's two wordings (mail 01MB6J81H343FD678Q4J6SPPN6), pinned as literals -------------


def test_the_reset_toast_says_the_form_changed_and_save_keeps_it():
    """Reset changes the form only. The old body, "Using default settings", read as if
    the defaults were already in effect."""
    toasts = (REPO / "web/static/js/toast-messages.js").read_text(encoding="utf-8")
    assert "title: 'Reset'," in toasts
    assert "body: 'Back to the default settings. Press Save Preferences to keep them.'," in toasts
    assert "Using default settings" not in toasts
    # The one caller is this page's reset.
    callers = [
        path.name
        for path in sorted((REPO / "templates").rglob("*.html"))
        if "preferences_reset" in path.read_text(encoding="utf-8")
    ]
    assert callers == ["personality-preferences.html"]


def test_the_radio_message_is_one_fixed_sentence_with_no_group_name_in_it():
    """It became reachable when the form validation started running (Arch's note). The
    old text built a noun from the group's name: "Please select a action"."""
    validation = (REPO / "web/static/js/form-validation.js").read_text(encoding="utf-8")
    radio = validation.split("requiredRadio:", 1)[1].split("},", 1)[0]
    assert "return group ? null : 'Please choose one of the options.';" in radio
    # No text is built from the group's name any more (a comment still quotes the old one).
    assert "${groupName" not in radio.replace('`input[name="${groupName}"]:checked`', "")
    assert "groupName.replace" not in radio
    # The one caller is this page.
    callers = [
        path.name
        for path in sorted((REPO / "templates").rglob("*.html"))
        if "requiredRadio(" in path.read_text(encoding="utf-8")
    ]
    assert callers == ["personality-preferences.html"]
