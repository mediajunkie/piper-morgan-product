"""Issue 2541: a question about one of the person's files is answered, not summarized.

Served on beta 2026-12-05: ``how many bags did section 2 collect in harbor-report.pdf?``
went to ``analyze_document`` and got the file's whole summary. Arch's 10-23 ruling had made
a document question the analyze operation (the ``qa_document`` alias); the question handler
had only a REST caller. Arch's ruling of 12-05: a new READ entry,
``answer_document_question``, resolves the person's own file and passes the whole message
to ``handle_question_document``. CXO's reply shape: code writes ``From {file name}:``; the
model answers in one or two sentences from the file only; code adds how much was read and,
after a not-found answer on a partial read, ``It may be in a part I didn't read.``

LAYER: the chat handler with the resolver and the question handler stubbed; the question
handler with the database, the file read and the model stubbed; the registry. No model, no
database. The routing itself (which sentences reach this entry) is a rule-7 measurement,
not pinned here.
DENOMINATOR: the reply shape for a found answer, a not-found answer on a whole read and on
a partial read, and a reply that is not the JSON asked for; no file bound; several files;
content missing; an unreadable type; the whole message reaches the model unchanged; the
first piece is what is read and the parts are counted; ``user_id`` on the model call; the
file fetch is owner-scoped; the entry is READ with the alias moved off analyze.
"""

import inspect
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from services.analysis.text_pieces import PIECE_CHARS
from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service import document_handlers as dh
from services.shared_types import IntentCategory

_USER = "3f7b8a52-2541-4b00-9e00-000000002541"
_QUESTION = "how many bags did section 2 collect in harbor-report.pdf?"
_HELD = "services.intent_service.document_handlers.resolve_held_files"
_ASK = "services.intent_service.document_handlers.handle_question_document"
_FILE = {"file_id": "f-1", "filename": "harbor-report.pdf"}


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


def _intent(message=_QUESTION):
    return Intent(
        category=IntentCategory.QUERY,
        action="answer_document_question",
        original_message=message,
        context={"original_message": message, "user_id": _USER},
    )


def _result(**over):
    base = {
        "file_id": "f-1",
        "filename": "harbor-report.pdf",
        "question": _QUESTION,
        "answer": "Section 2 collected 28 bags.",
        "found": True,
        "parts_in_file": 1,
        "parts_read": 1,
    }
    base.update(over)
    return base


# ── the reply a person reads ──


def test_code_names_the_source_first_then_the_answer():
    assert dh.question_reply(_result()) == (
        "From harbor-report.pdf:\n\nSection 2 collected 28 bags."
    )


def test_a_not_found_answer_on_a_whole_read_gets_no_note():
    reply = dh.question_reply(
        _result(answer="harbor-report.pdf doesn't say anything about pricing tiers.", found=False)
    )
    assert reply == (
        "From harbor-report.pdf:\n\nharbor-report.pdf doesn't say anything about pricing tiers."
    )


def test_a_partial_read_says_how_much_was_read_after_the_answer():
    reply = dh.question_reply(_result(parts_in_file=34, parts_read=1))
    assert reply.endswith("\n\nI read only the first part of this file, 1 of 34.")
    assert "It may be" not in reply and "first 1 of" not in reply


def test_a_not_found_answer_on_a_partial_read_adds_the_one_sentence():
    reply = dh.question_reply(
        _result(answer="The file doesn't say.", found=False, parts_in_file=34, parts_read=1)
    )
    assert reply.endswith(
        "\n\nI read only the first part of this file, 1 of 34. "
        "It may be in a part I didn't read."
    )


def test_with_no_flag_the_code_claims_nothing_about_it():
    reply = dh.question_reply(_result(found=None, parts_in_file=3, parts_read=1))
    assert "It may be in a part I didn't read." not in reply
    assert "I read only the first part of this file, 1 of 3." in reply


def test_the_lines_are_cxos():
    assert dh.QUESTION_SOURCE_LINE == "From {filename}:"
    assert dh.QUESTION_MAYBE_UNREAD_LINE == "It may be in a part I didn't read."


# ── the model's reply is read as JSON; its wording is never inspected ──


def test_the_flag_is_the_models_own():
    assert dh._read_question_reply(json.dumps({"answer": " 28 bags. ", "found": True})) == (
        "28 bags.",
        True,
    )
    assert (
        dh._read_question_reply(json.dumps({"answer": "It doesn't say.", "found": False}))[1]
        is False
    )
    fenced = "```json\n" + json.dumps({"answer": "28 bags.", "found": True}) + "\n```"
    assert dh._read_question_reply(fenced) == ("28 bags.", True)


@pytest.mark.parametrize("reply", ["Section 2 collected 28 bags.", "28 bags [section 2].", ""])
def test_plain_prose_is_shown_as_the_answer_with_no_flag(reply):
    answer, found = dh._read_question_reply(reply)
    assert answer == reply.strip() and found is None


@pytest.mark.parametrize(
    "reply",
    [
        '{"answer": "Section 2 collected 28 ba',  # cut short
        '```json\n{"answer": "Section 2 collec',  # cut inside a fence
        '{"answer": 28}',  # the answer is not text
        '{"found": true}',  # no answer
        "{not json at all}",
        "```json\n[1, 2]\n```",
    ],
)
def test_a_reply_that_set_out_to_be_json_and_cannot_be_read_is_unreadable(reply):
    """CXO's second fix: never shown to the person as the answer."""
    with pytest.raises(dh.QuestionReplyUnreadable):
        dh._read_question_reply(reply)


@pytest.mark.asyncio
async def test_an_unreadable_reply_says_cxos_line_and_none_of_the_reply(intent_service):
    with (
        patch(_HELD, new=AsyncMock(return_value=[_FILE])),
        patch(_ASK, new=AsyncMock(side_effect=dh.QuestionReplyUnreadable("not valid JSON"))),
    ):
        out = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert out.message == "I couldn't finish answering that. Please try again."
    assert out.success is False and "From harbor-report.pdf" not in out.message


def test_the_two_fixed_lines_are_cxos():
    assert dh.QUESTION_FIRST_PART_LINE == "I read only the first part of this file, 1 of {total}."
    assert dh.QUESTION_UNFINISHED_LINE == "I couldn't finish answering that. Please try again."
    # The summary path's own line is unchanged, and still used when more than one part is read.
    assert dh.question_reply(_result(parts_in_file=34, parts_read=8)).endswith(
        "I read the first 8 of 34 parts of this file."
    )


def test_a_flag_that_is_not_a_boolean_is_no_flag():
    assert dh._read_question_reply(json.dumps({"answer": "28.", "found": "yes"})) == ("28.", None)


def test_the_code_does_not_read_the_answers_wording():
    for fn in (dh.question_reply, dh._read_question_reply):
        src = inspect.getsource(fn)
        assert "doesn't say" not in src and "re." not in src.replace("result.", "")


# ── the chat handler ──


@pytest.mark.asyncio
async def test_a_question_gets_the_answer_not_a_summary(intent_service):
    with (
        patch(_HELD, new=AsyncMock(return_value=[_FILE])) as held,
        patch(_ASK, new=AsyncMock(return_value=_result())) as ask,
    ):
        out = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert out.message == "From harbor-report.pdf:\n\nSection 2 collected 28 bags."
    assert out.success is True and out.requires_clarification is False
    assert out.intent_data["action"] == "answer_document_question"
    held.assert_awaited_once_with(_QUESTION, _USER, "answer_document_question")
    # The person's WHOLE message goes to the model; nothing is extracted from it.
    ask.assert_awaited_once_with("f-1", _QUESTION, _USER)


@pytest.mark.asyncio
async def test_no_file_bound_is_the_existing_line_and_asks_no_model(intent_service):
    with (
        patch(_HELD, new=AsyncMock(return_value=[])),
        patch(_ASK, new=AsyncMock()) as ask,
    ):
        out = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert out.message == (
        "I don't see that document among your uploads. "
        "Paste the text here and I'll work with it."
    )
    ask.assert_not_awaited()


@pytest.mark.asyncio
async def test_several_files_are_listed_and_none_is_picked(intent_service):
    two = [_FILE, {"file_id": "f-2", "filename": "harbor-report.pdf"}]
    with (
        patch(_HELD, new=AsyncMock(return_value=two)),
        patch(_ASK, new=AsyncMock()) as ask,
    ):
        out = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert out.message.startswith("You've uploaded a few files and I'm not sure which one")
    assert out.intent_data["candidates"] == ["harbor-report.pdf", "harbor-report.pdf"]
    ask.assert_not_awaited()


@pytest.mark.asyncio
async def test_missing_content_and_an_unreadable_type_are_said_plainly(intent_service):
    from services.analysis.document_analyzer import UnsupportedDocumentTypeError

    with (
        patch(_HELD, new=AsyncMock(return_value=[_FILE])),
        patch(_ASK, new=AsyncMock(side_effect=FileNotFoundError("gone"))),
    ):
        gone = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert gone.success is False and "couldn't read its content" in gone.message
    assert "From harbor-report.pdf" not in gone.message
    with (
        patch(_HELD, new=AsyncMock(return_value=[_FILE])),
        patch(_ASK, new=AsyncMock(side_effect=UnsupportedDocumentTypeError(".zip"))),
    ):
        bad = await intent_service._handle_answer_document_question(_intent(), "wf-1")
    assert bad.success is False and "From harbor-report.pdf" not in bad.message


@pytest.mark.asyncio
async def test_with_no_person_nothing_is_looked_up(intent_service):
    intent = _intent()
    intent.context.pop("user_id")
    with (
        patch(_HELD, new=AsyncMock()) as held,
        patch("services.intent.intent_service._principal_from_intent", return_value=None),
    ):
        out = await intent_service._handle_answer_document_question(intent, "wf-1")
    held.assert_not_awaited()
    assert out.message.startswith("I don't see that document among your uploads.")


# ── the question handler: what is read, and for whom ──


async def _ask_about(text, reply, monkeypatch, owner_row=True):
    record = SimpleNamespace(
        storage_path=__file__, file_type="text/plain", filename="harbor-report.txt"
    )
    seen = {}

    async def _fetch(file_id, user_id, session):
        seen["fetch"] = (file_id, user_id)
        return record if owner_row else None

    @asynccontextmanager
    async def _scope():
        yield object()

    llm = SimpleNamespace(complete=AsyncMock(return_value=reply))
    monkeypatch.setattr(dh, "_get_uploaded_file", _fetch)
    monkeypatch.setattr(dh.AsyncSessionFactory, "session_scope_fresh", staticmethod(_scope))
    monkeypatch.setattr(dh, "read_file_from_storage", lambda path: text.encode())
    monkeypatch.setattr(dh, "llm_client", llm)
    out = await dh.handle_question_document("f-1", _QUESTION, _USER)
    return out, llm, seen


@pytest.mark.asyncio
async def test_a_file_that_fits_one_piece_is_read_whole(monkeypatch):
    text = "Section 2 collected 28 bags and 18 kilograms of metal. " * 40
    out, llm, seen = await _ask_about(
        text, json.dumps({"answer": "Section 2 collected 28 bags.", "found": True}), monkeypatch
    )
    kwargs = llm.complete.await_args.kwargs
    assert text in kwargs["prompt"] and _QUESTION in kwargs["prompt"]
    assert kwargs["task_type"] == "question_answering" and kwargs["user_id"] == _USER
    assert kwargs["response_format"] == {"type": "json_object"}
    assert (out["answer"], out["found"]) == ("Section 2 collected 28 bags.", True)
    assert (out["parts_in_file"], out["parts_read"]) == (1, 1)
    assert seen["fetch"] == ("f-1", _USER)  # fetched for the person who asked


@pytest.mark.asyncio
async def test_a_longer_file_has_its_first_piece_read_and_the_parts_counted(monkeypatch):
    text = ("Tide tables and ferry timings.\n\n" * 2000)[: PIECE_CHARS * 3 - 50]
    tail = "THE-LAST-PIECE-ONLY"
    out, llm, _seen = await _ask_about(
        text + tail, json.dumps({"answer": "It doesn't say.", "found": False}), monkeypatch
    )
    prompt = llm.complete.await_args.kwargs["prompt"]
    assert tail not in prompt  # only the first piece is sent
    assert out["parts_read"] == 1 and out["parts_in_file"] >= 3
    assert dh.question_reply(out).endswith("It may be in a part I didn't read.")


@pytest.mark.asyncio
async def test_a_file_the_person_does_not_own_is_not_found_and_no_model_is_asked(monkeypatch):
    with pytest.raises(FileNotFoundError):
        await _ask_about("text", "{}", monkeypatch, owner_row=False)


def test_the_file_fetch_filters_by_the_owner():
    """HOST's custody line (mail 01M949HV2F). The fetch's WHERE clause holds both the file
    id and the owner id, so another account's file with the same id is not returned. The
    name-to-id step is ``resolve_held_files``, which passes the asking person's id to
    the owner-scoped resolver on both of its paths."""
    fetch = inspect.getsource(dh._get_uploaded_file)
    assert "UploadedFileDB.id == file_id, UploadedFileDB.owner_id == user_id" in fetch
    held = inspect.getsource(dh.resolve_held_files)
    assert "resolver.exact_name_matches(resolver_view, user_id)" in held
    assert "resolver.resolve_file_reference(resolver_view, user_id)" in held
    assert "if not user_id or not message:" in held


def test_the_prompt_holds_cxos_line_and_no_code_comment():
    prompt = dh.QUESTION_PROMPT
    assert (
        "If the file does not contain the answer, say so in one sentence and do not "
        "summarize the file" in prompt
    )
    assert "one or two sentences" in prompt and '"found"' in prompt
    assert "#" not in prompt
    prompt.format(filename="a.pdf", content="c", question="q")


# ── the catalog ──


def test_the_entry_is_a_read_and_the_question_alias_left_analyze():
    from services.intent_service.workflow_entries import EffectClass, register_default_workflows
    from tests.unit.services.intent_service.test_link_repo_held_ask_2308 import (
        get_action_workflows,
    )

    register_default_workflows()
    wf = get_action_workflows()
    entry = wf["answer_document_question"]
    assert entry.effect == EffectClass.READ and entry.flip_group == "read_referent"
    assert wf["qa_document"] is entry
    assert wf["analyze_document"] is not entry and wf["analyze_file"] is wf["analyze_document"]
    assert "summary" in entry.description and "question" in entry.description
