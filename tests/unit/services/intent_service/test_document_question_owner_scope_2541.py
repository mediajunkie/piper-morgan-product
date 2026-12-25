"""Issue 2541, HOST's custody condition (Arch: run it before landing): a document question
never reads another account's file, even one with the same name and the same bytes.

Two accounts in the REAL test database each hold an uploaded file named
``harbor-report.pdf`` with the same type, size and stored bytes (the ``uploaded_files``
table has no content-hash column; "same content" here is the same bytes at each row's
storage path). Issue 2465 was a case a source read said could not happen, so this runs
the real repository, the real resolver and the real fetch.

LAYER: Postgres (the suite's test database) through ``FileRepository``, ``FileResolver``
and ``document_handlers._get_uploaded_file``, inside a transaction that is rolled back.
No model.
DENOMINATOR: the exact-name path, the resolve-reference path, the fetch by id (own file,
the other account's file), an account with no files, and both directions (A asking, B
asking).
"""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import text

from services.database.models import UploadedFileDB
from services.database.repositories import ArtifactRepository
from services.domain.models import Intent
from services.file_context.exceptions import AmbiguousFileReferenceError
from services.file_context.file_resolver import FileResolver
from services.intent_service import document_handlers as dh
from services.repositories.file_repository import FileRepository
from services.shared_types import IntentCategory

NAME = "harbor-report.pdf"
QUESTION = f"how many bags did section 2 collect in {NAME}?"


async def _user(session, user_id):
    await session.execute(
        text(
            """
            INSERT INTO users (id, username, email, password_hash, is_active, is_verified,
                               created_at, updated_at, role, is_alpha)
            VALUES (:id, :username, :email, '', true, false, :now, :now, 'user', true)
            ON CONFLICT (id) DO NOTHING
            """
        ),
        {
            "id": user_id,
            "username": f"q2541_{user_id[:8]}",
            "email": f"q2541_{user_id[:8]}@example.com",
            "now": datetime.now(timezone.utc),
        },
    )


async def _file(session, owner_id):
    file_id = str(uuid4())
    session.add(
        UploadedFileDB(
            id=file_id,
            owner_id=owner_id,
            filename=NAME,
            file_type="application/pdf",
            file_size=18_500,
            storage_path="/tmp/same-bytes/harbor-report.pdf",  # the same bytes for both
            upload_time=datetime.now(timezone.utc),
            file_metadata={},
        )
    )
    await session.flush()
    return file_id


def _view():
    return Intent(
        category=IntentCategory.ANALYSIS,
        action="analyze_document",
        original_message=QUESTION,
        context={"original_message": QUESTION},
    )


def _resolver(session):
    return FileResolver(FileRepository(session), artifact_repository=ArtifactRepository(session))


@pytest.mark.asyncio
async def test_each_account_resolves_only_its_own_same_named_file(async_transaction):
    a, b, nobody = str(uuid4()), str(uuid4()), str(uuid4())
    async with async_transaction as session:
        for user in (a, b, nobody):
            await _user(session, user)
        file_a, file_b = await _file(session, a), await _file(session, b)
        resolver = _resolver(session)

        for asker, own, other in ((a, file_a, file_b), (b, file_b, file_a)):
            named = await resolver.exact_name_matches(_view(), asker)
            assert [str(f.id) for f in named] == [own]
            assert other not in [str(f.id) for f in named]
            try:
                resolved, confidence = await resolver.resolve_file_reference(_view(), asker)
            except AmbiguousFileReferenceError as e:  # pragma: no cover - would be the bug
                pytest.fail(f"one file per account, yet ambiguous: {[str(f.id) for f in e.files]}")
            assert str(resolved) == own and confidence > 0

        # An account with no files gets nothing: not A's file, not B's.
        assert await resolver.exact_name_matches(_view(), nobody) == []
        resolved, _confidence = await resolver.resolve_file_reference(_view(), nobody)
        assert resolved is None


@pytest.mark.asyncio
async def test_the_fetch_by_id_returns_a_file_only_to_its_owner(async_transaction):
    a, b = str(uuid4()), str(uuid4())
    async with async_transaction as session:
        for user in (a, b):
            await _user(session, user)
        file_a, file_b = await _file(session, a), await _file(session, b)

        assert (await dh._get_uploaded_file(file_a, a, session)).id == file_a
        assert (await dh._get_uploaded_file(file_b, b, session)).id == file_b
        # The other account's id, even though the name and the bytes are the same.
        assert await dh._get_uploaded_file(file_b, a, session) is None
        assert await dh._get_uploaded_file(file_a, b, session) is None


# ── HOST's four cases, through the chat handler (mail 01M94B3EWA) ──────────────────────────
# The handler opens its own database sessions, so these rows are COMMITTED to the test
# database and removed afterwards. The model is a stub that records whether it was asked.

import json  # noqa: E402
from unittest.mock import AsyncMock, patch  # noqa: E402

from services.database.session_factory import AsyncSessionFactory  # noqa: E402
from services.intent.intent_service import IntentService  # noqa: E402

ONLY_A = "only-a-ledger-notes.txt"
A_TEXT = "ACCOUNT-A-PRIVATE: section 2 collected 28 bags."
ANSWER = json.dumps({"answer": "Section 2 collected 28 bags.", "found": True})


@pytest.fixture
async def two_accounts(tmp_path):
    """A and B each own ``harbor-report.pdf`` with identical bytes; A alone owns
    ``only-a-ledger-notes.txt``; C owns two files both named ``harbor-report.pdf``."""
    ids = {"a": str(uuid4()), "b": str(uuid4()), "c": str(uuid4())}
    files = {}

    def _stored(label, name, body):
        path = tmp_path / label / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        return str(path)

    rows = [
        ("a_report", ids["a"], NAME, "The harbor report. Section 2 collected 28 bags."),
        ("b_report", ids["b"], NAME, "The harbor report. Section 2 collected 28 bags."),
        ("a_only", ids["a"], ONLY_A, A_TEXT),
        ("c_one", ids["c"], NAME, "C's first copy."),
        ("c_two", ids["c"], NAME, "C's second copy."),
    ]
    async with AsyncSessionFactory.session_scope() as session:
        for user in ids.values():
            await _user(session, user)
        for label, owner, name, body in rows:
            file_id = str(uuid4())
            session.add(
                UploadedFileDB(
                    id=file_id,
                    owner_id=owner,
                    filename=name,
                    file_type="text/plain",
                    file_size=len(body),
                    storage_path=_stored(label, name, body),
                    upload_time=datetime.now(timezone.utc),
                    file_metadata={},
                )
            )
            files[label] = file_id
        await session.commit()
    try:
        yield SimpleNamespace(ids=ids, files=files)
    finally:
        async with AsyncSessionFactory.session_scope() as session:
            # Issue 2813: a document record links to its upload with RESTRICT, so any
            # record goes before the upload.
            await session.execute(
                text("DELETE FROM documents WHERE uploaded_file_id = ANY(:ids)"),
                {"ids": list(files.values())},
            )
            await session.execute(
                text("DELETE FROM uploaded_files WHERE id = ANY(:ids)"),
                {"ids": list(files.values())},
            )
            await session.execute(
                text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": list(ids.values())}
            )
            await session.commit()


def _service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


def _turn(message, user_id):
    return Intent(
        category=IntentCategory.QUERY,
        action="analyze_document",
        original_message=message,
        context={"original_message": message, "user_id": user_id},
    )


def _model():
    return SimpleNamespace(complete=AsyncMock(return_value=ANSWER))


@pytest.fixture(autouse=True)
def fact_mode(monkeypatch):
    """The op-local mode call answers ``fact`` in these cases, so each one reaches the
    question path it is about. It is a stand-in: no model is asked for the mode either."""
    from services.intent_service.document_mode_resolve import DocumentMode

    async def _resolve(message, *, llm_service, user_id):
        return DocumentMode(outcome="fact")

    monkeypatch.setattr(
        "services.intent_service.document_mode_resolve.resolve_document_mode", _resolve
    )


@pytest.mark.asyncio
async def test_case_1_each_account_is_answered_from_its_own_same_named_file(two_accounts):
    for asker, own, other in (("b", "b_report", "a_report"), ("a", "a_report", "b_report")):
        model, read_paths = _model(), []
        real_read = dh.read_file_from_storage

        def _spy(path, _real=real_read, _seen=read_paths):
            _seen.append(path)
            return _real(path)

        with (
            patch.object(dh, "llm_client", model),
            patch.object(dh, "read_file_from_storage", _spy),
        ):
            out = await _service()._analyze_bound_held_file(
                _turn(QUESTION, two_accounts.ids[asker]), "wf"
            )
        assert out.intent_data["file_id"] == two_accounts.files[own]
        assert out.intent_data["file_id"] != two_accounts.files[other]
        assert len(read_paths) == 1 and f"/{own}/" in read_paths[0]  # the asker's own bytes
        assert out.message.startswith(f"From {NAME}:")
        assert model.complete.await_count == 1
        assert model.complete.await_args.kwargs["user_id"] == two_accounts.ids[asker]


@pytest.mark.asyncio
async def test_case_2_a_name_only_a_has_is_not_found_for_b_and_no_model_is_asked(
    two_accounts, caplog
):
    model = _model()
    with patch.object(dh, "llm_client", model):
        out = await _service()._analyze_bound_held_file(
            _turn(f"what does {ONLY_A} say about section 2?", two_accounts.ids["b"]), "wf"
        )
    assert model.complete.await_count == 0
    # Nothing of B's is bound by that name, so the held-file step answers nothing (the
    # analyze handler then gives its own not-found line); A's file is never read.
    assert out is None
    assert "ACCOUNT-A-PRIVATE" not in caplog.text


@pytest.mark.asyncio
async def test_case_3_as_file_id_in_bs_turn_is_not_found_and_no_model_is_asked(two_accounts):
    model = _model()
    with patch.object(dh, "llm_client", model):
        with pytest.raises(FileNotFoundError):
            await dh.handle_question_document(
                two_accounts.files["a_only"], QUESTION, two_accounts.ids["b"]
            )
        # The same through the chat handler, with A's id handed to B's turn as a bound file.
        crafted = [{"file_id": two_accounts.files["a_only"], "filename": ONLY_A}]
        with patch.object(dh, "resolve_held_files", new=AsyncMock(return_value=crafted)):
            out = await _service()._analyze_bound_held_file(
                _turn(QUESTION, two_accounts.ids["b"]), "wf"
            )
    assert model.complete.await_count == 0
    assert out.success is False and "couldn't read its content" in out.message
    assert "ACCOUNT-A-PRIVATE" not in out.message and "From " not in out.message


@pytest.mark.asyncio
async def test_case_4_two_same_named_files_in_one_account_are_listed_and_none_is_read(
    two_accounts,
):
    model = _model()
    with patch.object(dh, "llm_client", model):
        out = await _service()._analyze_bound_held_file(
            _turn(QUESTION, two_accounts.ids["c"]), "wf"
        )
    assert model.complete.await_count == 0
    assert out.message.startswith("You've uploaded a few documents and I'm not sure which one")
    assert out.intent_data["candidates"] == [NAME, NAME]
