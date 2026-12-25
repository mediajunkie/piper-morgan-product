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
