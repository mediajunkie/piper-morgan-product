"""Issue 2905: the confidence display control is retired; its stored value is kept.

The page no longer shows the control (pinned on the rendered page in
``test_personality_page_says_not_used_2902.py``). This file pins the script's side of
"stored values kept": the page still loads ``confidence_style`` from the server into
its config and sends the whole config back on save, and a reset does not overwrite it.

LAYER: the template file's text. NOT COVERED: the script running in a browser.
"""

from pathlib import Path

TEMPLATE = (
    Path(__file__).resolve().parents[3] / "templates" / "personality-preferences.html"
).read_text(encoding="utf-8")


def test_the_loaded_config_is_what_a_save_sends_back():
    assert "currentConfig = result.data;" in TEMPLATE
    assert "body: JSON.stringify(currentConfig)," in TEMPLATE


def test_a_reset_keeps_the_stored_confidence_value():
    reset = TEMPLATE.split("function resetToDefaults()", 1)[1].split("function ", 1)[0]
    assert "confidence_style: currentConfig.confidence_style," in reset
    assert 'confidence_style: "contextual"' not in reset


def test_nothing_in_the_script_reads_or_requires_the_removed_control():
    assert "confidence-group" not in TEMPLATE
    assert "requiredRadio('confidence')" not in TEMPLATE
    assert 'name="confidence"' not in TEMPLATE
