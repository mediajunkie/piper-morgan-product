"""Issue 2839: a saved reply with no title is named ``document-<id>.md``.

2818 retired "artifact" from anything a person reads. The fallback file name of
a saved reply still said ``artifact-65b380fa.md`` on the Documents page, in the
preview heading and in the Remove question (Web's served read, CXO's ruling).
The name is computed when the page is built, so rows saved earlier change too.
"""

from services.file_context.artifact_view import artifact_filename
from web.api.routes.files import _artifact_zip_name

_ID = "65b380fa-1111-2222-3333-444444444444"


def test_an_untitled_saved_reply_is_named_document_and_its_id():
    assert artifact_filename(None, _ID) == "document-65b380fa.md"
    assert artifact_filename("   ", _ID) == "document-65b380fa.md"


def test_a_title_of_only_punctuation_falls_back_to_document():
    assert artifact_filename("???", _ID) == "document.md"


def test_a_titled_saved_reply_keeps_its_title():
    assert artifact_filename("Q3 roadmap", _ID) == "Q3-roadmap.md"


def test_the_bulk_download_uses_the_same_names():
    for title in (None, "???", "Q3 roadmap"):
        assert _artifact_zip_name(title, _ID) == artifact_filename(title, _ID)
