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
        action="answer_document_question",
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
