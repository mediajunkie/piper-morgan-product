"""Issue 2818: one word, "document", for the thing Piper keeps.

CXO's ruling (2026-12-24, mail 01MAN82V0YX6T3WKP1GQ24ZJTQ, and the eleven further
lines in 01MANBWR0KG44533VPRNCH88R5): a person reads "document" for everything on
the Documents page, uploaded or written by Piper. "Upload" is only how it got
there. "File" is only the act of choosing one from the computer, a file type, a
file name and a path on disk. "Artifact" and "saved output" are in nothing a person
reads.

What this pins:
- no string a reply-bearing module builds uses a retired form, except the lines
  listed one by one in EXCEPTIONS, each with its reason;
- the page and its scripts do not carry the seven retired labels;
- the ruled sentences are in the source, word for word.

LAYER: source strings (the string literals of nine modules, read by ``ast``, without
docstrings and log calls; two templates and two scripts as text).
NOT COVERED: what the model writes in its own replies, and a sentence assembled from
parts in a module not listed here.
"""

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]

#: The modules whose strings a person reads about documents.
REPLY_MODULES = (
    "services/intent_service/handlers/documents.py",
    "services/intent_service/document_handlers.py",
    "services/intent_service/rail_read_failure.py",
    "services/intent_service/workflow_entries.py",
    "web/api/routes/files.py",
    "web/api/routes/artifacts.py",
)

#: The retired forms. Each is a noun use: "file" beside a verb of choosing is not here.
RETIRED = (
    ("artifact", re.compile(r"\bartifacts?\b", re.I)),
    ("saved output", re.compile(r"\bsaved outputs?\b", re.I)),
    ("your uploads", re.compile(r"\b(your|my) uploads\b", re.I)),
    ("your files", re.compile(r"\byour files\b", re.I)),
    ("uploaded file", re.compile(r"\buploaded files?\b", re.I)),
    ("a few files", re.compile(r"\ba few files\b", re.I)),
    ("those files", re.compile(r"\b(those|these) files\b", re.I)),
    ("the Files page", re.compile(r"\bFiles page\b")),
)

#: (module, the start of the string) -> why it stays. One line each, as CXO asked.
EXCEPTIONS: dict = {
    (
        "services/intent_service/workflow_entries.py",
        "Compare documents from the user's uploaded files side by side; without",
    ): "a tool description the router reads, never a person; changing it is a router change",
    (
        "services/intent_service/workflow_entries.py",
        "Analyze one document the user names: one of their uploaded files, or a",
    ): "a tool description the router reads, never a person; changing it is a router change",
}

LOG_NAMES = {"logger", "log", "logging"}


def _is_sentence(text: str) -> bool:
    """A string a person could read: it has a space and a letter. Keys, kinds, paths
    and event names (``"artifact"``, ``"/api/v1/artifacts"``) are not sentences."""
    stripped = text.strip()
    return " " in stripped and any(ch.isalpha() for ch in stripped)


def read_strings(source: str):
    """Every sentence-like string literal in ``source`` with its line, leaving out
    docstrings and the arguments of log calls."""
    tree = ast.parse(source)
    skipped = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            skipped.add(id(body[0].value))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in LOG_NAMES
        ):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Constant):
                    skipped.add(id(inner))
    found = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in skipped
            and _is_sentence(node.value)
        ):
            found.append((node.lineno, node.value))
    return found


def retired_uses(module: str, source: str):
    """``(module, form, start of the string)`` for each retired form a string uses."""
    hits = []
    for _line, text in read_strings(source):
        for name, pattern in RETIRED:
            if pattern.search(text):
                hits.append((module, name, " ".join(text.split())[:70]))
    return hits


def _all_uses():
    uses = []
    for module in REPLY_MODULES:
        uses.extend(retired_uses(module, (ROOT / module).read_text(encoding="utf-8")))
    return uses


def test_no_reply_string_uses_a_retired_form_outside_the_named_exceptions():
    unexpected = [use for use in _all_uses() if (use[0], use[2]) not in EXCEPTIONS]
    assert unexpected == [], (
        "a string a person reads uses a retired word for a document (issue 2818): " f"{unexpected}"
    )


def test_every_named_exception_still_exists():
    present = {(use[0], use[2]) for use in _all_uses()}
    stale = sorted(key for key in EXCEPTIONS if key not in present)
    assert stale == [], f"exceptions that no longer match a string; remove them: {stale}"


def test_every_named_exception_carries_its_reason():
    assert all(isinstance(why, str) and len(why) > 20 for why in EXCEPTIONS.values())


@pytest.mark.parametrize(
    "line",
    [
        'message = "I don\'t see that among your uploads."',
        'detail = "Failed to save artifact."',
        'x = f"I read {name} from your files."',
        'reply = "Name two uploaded files, please."',
        'reply = "Upload it on the Files page and ask again."',
        'label = "A saved output of yours"',
    ],
)
def test_the_scan_catches_each_retired_form(line):
    assert retired_uses("throwaway.py", line) != []


@pytest.mark.parametrize(
    "line",
    [
        'detail = "Choose a file first."',
        'detail = "That file is too large."',
        'kind = "artifact"',
        'path = "/api/v1/artifacts"',
        'logger.info("artifact saved for owner")',
        'def f():\n    """Save an artifact for the owner."""\n    return 1',
        'reply = "I read it from your documents."',
    ],
)
def test_the_scan_leaves_what_the_ruling_keeps(line):
    assert retired_uses("throwaway.py", line) == []


#: The seven labels the page and its scripts no longer carry.
RETIRED_PAGE_LABELS = (
    ("templates/files.html", "Generated artifacts"),
    ("templates/files.html", "this artifact"),
    ("templates/files.html", "Rename artifact"),
    ("templates/files.html", "New artifact name"),
    ("web/static/js/chat.js", "Saved to your files"),
    ("web/static/js/toast-messages.js", "Added to your files"),
    ("templates/components/command_palette.html", "See what I know about your files"),
    ("web/static/js/toast-messages.js", "File ready"),
    ("web/static/js/toast-messages.js", "File removed"),
)


@pytest.mark.parametrize("path,label", RETIRED_PAGE_LABELS)
def test_the_page_no_longer_carries_a_retired_label(path, label):
    assert label not in (ROOT / path).read_text(encoding="utf-8")


#: The ruled words, as written in the source. A sentence split across two string
#: literals is pinned by the part that carries the changed word.
RULED_LINES = (
    ("services/intent_service/handlers/documents.py", "among the ones you've uploaded. "),
    ("services/intent_service/handlers/documents.py", "Name a document you've uploaded "),
    ("services/intent_service/handlers/documents.py", "You've uploaded a few documents and"),
    ("services/intent_service/handlers/documents.py", "Tell me the exact name, or paste"),
    ("services/intent_service/handlers/documents.py", "or 'that document'}' in your documents but"),
    ("services/intent_service/handlers/documents.py", "' from your documents.\""),
    ("services/intent_service/workflow_entries.py", "Name two you've uploaded, or paste"),
    ("services/intent_service/workflow_entries.py", "one on the Documents page and ask me again"),
    ("services/intent_service/workflow_entries.py", "You've uploaded a few documents and"),
    ("services/intent_service/workflow_entries.py", "I found those documents but couldn't"),
    (
        "services/intent_service/workflow_entries.py",
        "I had trouble reading your documents just now.",
    ),
    ("services/intent_service/workflow_entries.py", "among your documents. Paste the text"),
    ("services/intent_service/workflow_entries.py", "from your documents.\\n\\n"),
    (
        "services/intent_service/workflow_entries.py",
        "I found a reference to a document you uploaded but",
    ),
    ("services/intent_service/rail_read_failure.py", '"your uploaded documents"'),
    (
        "services/intent/intent_service.py",
        "You can upload documents on the Documents page (/files)",
    ),
    ("web/api/routes/files.py", "This document is no longer available. Please upload it again."),
    ("web/api/routes/files.py", "I couldn't upload that document."),
    ("web/api/routes/files.py", "I couldn't list your documents."),
    ("web/api/routes/files.py", "I couldn't open that document."),
    ("web/api/routes/files.py", "I couldn't delete that document."),
    ("web/api/routes/files.py", "I couldn't download that document."),
    ("web/api/routes/files.py", "I couldn't preview that document."),
    ("web/api/routes/files.py", "I couldn't find that document."),
    ("web/api/routes/artifacts.py", "I couldn't save that document."),
    ("web/api/routes/artifacts.py", "I couldn't list your documents."),
    ("web/api/routes/artifacts.py", "I couldn't find that document."),
    ("web/api/routes/artifacts.py", "I couldn't open that document."),
    ("web/api/routes/artifacts.py", "I couldn't delete that document."),
    ("web/api/routes/artifacts.py", "I couldn't rename that document."),
    ("web/api/routes/artifacts.py", '"Saved document"'),
    ("templates/files.html", ">Documents Piper wrote<"),
    ("templates/files.html", "const fallback = 'this document';"),
    ("templates/files.html", "title: 'Rename document',"),
    ("templates/files.html", 'aria-label="New document name"'),
    ("web/static/js/chat.js", "'✓ Saved to your documents'"),
    ("web/static/js/toast-messages.js", "body: 'Added to your documents'"),
    ("web/static/js/toast-messages.js", "body: 'Document ready'"),
    ("web/static/js/toast-messages.js", "body: 'Document removed'"),
    ("templates/components/command_palette.html", "description: 'See your documents',"),
)


@pytest.mark.parametrize("path,words", RULED_LINES)
def test_the_ruled_words_are_in_the_source(path, words):
    assert words in (ROOT / path).read_text(encoding="utf-8")


#: Kept by the ruling: the act of choosing a file from the computer, and a size limit.
KEPT_LINES = (
    ("web/api/routes/files.py", "Choose a file first."),
    ("web/api/routes/files.py", "That file is too large."),
)


@pytest.mark.parametrize("path,words", KEPT_LINES)
def test_the_lines_about_choosing_a_file_are_kept(path, words):
    assert words in (ROOT / path).read_text(encoding="utf-8")


# ── The Documents page: every visible string (CXO 2026-12-24, 01MANGBYNYA) ──────
#
# Arch found four visible lines the named labels above did not cover, so the page is
# scanned whole. Visible means what a person reads or a screen reader says: text
# nodes, ``title``, ``aria-label``, ``placeholder``, a template ``set`` message, and
# the strings a dialog or toast shows. Class names, ids, ``value=`` attributes,
# JavaScript identifiers and console text are code and are not read (Arch,
# 01MANGFMRTG). ``${…}`` inside a string is code too and is removed before the read.

DOCUMENTS_PAGE = "templates/files.html"

_VISIBLE = (
    r">([^<>{}`$]*[A-Za-z][^<>{}`$]*)<",
    r"\b(?:aria-label|title|placeholder|alt)=\"([^\"]*)\"",
    r"\{%\s*set\s+\w+\s*=\s*\"([^\"]*)\"",
    r"\b(?:title|body|message|label|confirmText|cancelText|textContent|innerText)\s*[:=]\s*'((?:[^'\\]|\\.)*)'",
    r"\b(?:title|body|message|label|confirmText|cancelText|textContent|innerText)\s*[:=]\s*\"([^\"]*)\"",
    r"\b(?:title|body|message|label|confirmText|cancelText|textContent|innerText)\s*[:=]\s*`([^`]*)`",
    r"\|\|\s*'((?:[^'\\]|\\.)* (?:[^'\\]|\\.)*)'",  # a fallback sentence, never one word of code
)
_PAGE_RETIRED = re.compile(r"\b(files?|artifacts?|uploads)\b", re.IGNORECASE)
_INTERPOLATED = re.compile(r"\$\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}")

#: Visible lines that keep "file", each with CXO's reason. Choosing something from the
#: computer is a file; once Piper holds it, it is a document.
PAGE_KEPT = {
    "Drop files to upload": "choosing from the computer (CXO 01MANGBYNYA)",
    "Select File": "choosing from the computer (CXO 01MANGBYNYA)",
    "Choose file": "choosing from the computer (CXO 01MANGPQS2H)",
    "Please select a file": "choosing from the computer (CXO 01MANGPQS2H)",
    "Check file size and try again": "the file just chosen, and its size (CXO 01MANGPQS2H)",
}


def visible_strings(source: str):
    """Every visible string of a template, whitespace collapsed, code removed."""
    found = []
    for pattern in _VISIBLE:
        for match in re.finditer(pattern, source):
            text = " ".join(_INTERPOLATED.sub("", match.group(1)).split())
            if text and text not in found:
                found.append(text)
    return found


def page_retired_uses(source: str):
    return [t for t in visible_strings(source) if _PAGE_RETIRED.search(t) and t not in PAGE_KEPT]


def test_the_documents_page_says_document_in_every_visible_string():
    source = (ROOT / DOCUMENTS_PAGE).read_text(encoding="utf-8")
    assert page_retired_uses(source) == [], (
        "a visible string on the Documents page uses a retired word (issue 2818); change it "
        "to CXO's words, or name it in PAGE_KEPT with CXO's reason"
    )


def test_every_kept_page_line_is_still_on_the_page():
    """A kept line that left the page is a stale exception."""
    seen = visible_strings((ROOT / DOCUMENTS_PAGE).read_text(encoding="utf-8"))
    assert [line for line in PAGE_KEPT if line not in seen] == []


@pytest.mark.parametrize(
    "markup",
    [
        '<option value="file">Uploaded files</option>',
        '<p class="empty-state-message">You can upload files, connect Notion.</p>',
        '<button aria-label="Download selected files">x</button>',
        '<div role="dialog" aria-label="File preview"></div>',
        '{% set message = "You can upload files, connect Notion." %}',
        "ToastMessages.info('x', { body: 'Showing the first part of a large file' });",
        "ToastMessages.success('x', { body: `${n} of ${files.length} files uploaded` });",
        "const fallback = kind === 'artifact' ? 'x' : name || 'this artifact';",
    ],
)
def test_the_page_scan_catches_a_visible_retired_word(markup):
    assert page_retired_uses(markup) != []


@pytest.mark.parametrize(
    "markup",
    [
        '<div class="file-card" id="files-container"></div>',
        '<option value="file">Documents you uploaded</option>',
        "await loadFiles(); const kind = f.kind || 'file';",
        "console.error('Error loading files:', error);",
        "ToastMessages.error('x', { body: `\"${file.name}\" failed to upload` });",
        '<span class="drop-overlay-label">Drop files to upload</span>',
    ],
)
def test_the_page_scan_leaves_code_and_the_kept_lines(markup):
    assert page_retired_uses(markup) == []


PAGE_RULED = (
    '<option value="file">Documents you uploaded</option>',
    # Issue 2914 (CXO, 12-30): the empty-state line changed and is held once in the template,
    # so these two rows read the new line and the two places that use it. The word 2818
    # ruled on ("document", not "file") is still in it.
    '{% set documents_empty_message = "Upload a document here, then ask me about it in chat',
    "{% set message = documents_empty_message %}",
    '<p class="empty-state-message">{{ documents_empty_message }}</p>',
    "Showing the first part of a large document — download for the full content.",
    'aria-label="Download selected documents"',
    'role="dialog" aria-label="Document preview"',
    "${succeeded} of ${files.length} documents uploaded",
    # Issue 2828 (CXO): the empty state, in the template and in the script that redraws it.
    "{% set title = 'No documents yet.' %}",
    '<h2 class="empty-state-title">No documents yet.</h2>',
)


def test_the_documents_page_has_one_name_for_the_place_2828():
    """Issue 2828 (CXO): "knowledge base" was a second name for the Documents page that
    a person is given nowhere else."""
    assert "knowledge base" not in (ROOT / DOCUMENTS_PAGE).read_text(encoding="utf-8").lower()


@pytest.mark.parametrize("words", PAGE_RULED)
def test_the_documents_page_holds_the_ruled_line(words):
    assert words in (ROOT / DOCUMENTS_PAGE).read_text(encoding="utf-8")
