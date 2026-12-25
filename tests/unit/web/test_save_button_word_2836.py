"""Issue 2836: the chat's save button says "document", not "artifact".

2818 retired "artifact" from anything a person reads. Its census read Python
strings and templates and missed the JavaScript, where the button on a long
reply still said "Save as artifact" (CXO's find). CXO's words: "💾 Save as
document", on the button and on the text it returns to after a failed save.

The scan below reads every script under web/static/js, so a later button or
toast that sets a person-read string with the old word fails here too.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JS_DIR = ROOT / "web" / "static" / "js"

# A line that sets text a person reads.
SETS_READ_TEXT = re.compile(
    r"\b(textContent|innerText|innerHTML|placeholder|title)\s*=|showToast\("
)


def test_the_save_button_says_document_on_both_lines():
    text = (JS_DIR / "chat.js").read_text(encoding="utf-8")
    assert text.count("btn.textContent = '💾 Save as document';") == 2
    assert "Save as artifact'" not in text


def test_no_script_sets_person_read_text_with_the_old_word():
    scripts = sorted(JS_DIR.rglob("*.js"))
    assert scripts, "no scripts found under web/static/js"
    hits = []
    for path in scripts:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if SETS_READ_TEXT.search(line) and re.search(r"artifact", line, re.I):
                # A string literal on the line must hold the word; an identifier
                # such as addSaveArtifactButton is not something a person reads.
                literals = re.findall(r"'[^']*'|\"[^\"]*\"|`[^`]*`", line)
                if any(re.search(r"artifact", lit, re.I) and " " in lit for lit in literals):
                    hits.append(f"{path.relative_to(ROOT)}:{number}: {line.strip()}")
    assert hits == []
