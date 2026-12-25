"""Issue 2814: the upload route writes an upload and its document record together.

On Postgres, through the route functions (the house pattern of
``test_files_durable_storage_1401.py``): a real user, the real foreign keys.

- An upload writes its ``uploaded_files`` row and its ``documents`` row.
- When the record cannot be written, neither row is kept and the bytes are removed.
- Deleting the file through the route removes the record first, then the upload.
"""

import hashlib
import io
import os
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from starlette.datastructures import Headers, UploadFile

from services.repositories.document_repository import DocumentRepository
from tests.db_url import local_db_url
from web.api.routes.files import delete_file, upload_file

_DB_URL = local_db_url()
BODY = b"# Notes\n\nOne line.\n"


@pytest.fixture
async def owner():
    """One user row; yields (factory, user_id); removes what the test made, records first."""
    engine = create_async_engine(_DB_URL, echo=False)
    factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    uid = str(uuid4())
    now = datetime.now(timezone.utc)
    async with factory() as s:
        await s.execute(
            text(
                "INSERT INTO users (id, username, email, is_active, is_verified, "
                "created_at, updated_at, role, is_alpha) "
                "VALUES (:id, :u, :e, true, true, :now, :now, 'user', true)"
            ),
            {
                "id": uid,
                "u": f"f2814_{uid[:8]}",
                "e": f"f2814_{uid[:8]}@test.example.com",
                "now": now,
            },
        )
        await s.commit()
    try:
        yield factory, uid
    finally:
        async with factory() as s:
            await s.execute(
                text("DELETE FROM documents WHERE owner_id = CAST(:u AS uuid)"), {"u": uid}
            )
            await s.execute(
                text("DELETE FROM uploaded_files WHERE owner_id = CAST(:u AS uuid)"), {"u": uid}
            )
            await s.execute(text("DELETE FROM users WHERE id = :u"), {"u": uid})
            await s.commit()
        await engine.dispose()


def _upload() -> UploadFile:
    return UploadFile(
        file=io.BytesIO(BODY),
        filename="notes.md",
        headers=Headers({"content-type": "text/markdown"}),
    )


async def _rows(factory, uid: str):
    async with factory() as s:
        files = (
            await s.execute(
                text("SELECT id FROM uploaded_files WHERE owner_id = CAST(:u AS uuid)"), {"u": uid}
            )
        ).fetchall()
        records = (
            await s.execute(
                text(
                    "SELECT source_kind, uploaded_file_id, artifact_id, chromadb_base_id, "
                    "is_global_pm_domain, content_sha256, title "
                    "FROM documents WHERE owner_id = CAST(:u AS uuid)"
                ),
                {"u": uid},
            )
        ).fetchall()
    return files, records


@pytest.mark.asyncio
async def test_an_upload_writes_its_row_and_its_record(owner, tmp_path):
    factory, uid = owner
    with patch.dict(os.environ, {"UPLOAD_DIR": str(tmp_path)}):
        result = await upload_file(file=_upload(), current_user=SimpleNamespace(sub=uid))
    files, records = await _rows(factory, uid)
    assert [f.id for f in files] == [result["file_id"]]
    (record,) = records
    assert record.source_kind == "uploaded"
    assert record.uploaded_file_id == result["file_id"]
    assert record.artifact_id is None
    assert record.chromadb_base_id is None  # nothing is indexed by an upload
    assert record.is_global_pm_domain is False  # a person's upload is never global
    assert record.content_sha256 == hashlib.sha256(BODY).hexdigest()  # of the bytes as sent
    assert record.title is None


@pytest.mark.asyncio
async def test_an_upload_whose_record_fails_keeps_neither_row_nor_the_bytes(owner, tmp_path):
    factory, uid = owner

    async def refuse(*_args, **_kwargs):
        raise RuntimeError("the record write failed")

    with patch.dict(os.environ, {"UPLOAD_DIR": str(tmp_path)}):
        with patch.object(DocumentRepository, "record_upload", refuse):
            with pytest.raises(HTTPException) as raised:
                await upload_file(file=_upload(), current_user=SimpleNamespace(sub=uid))
    assert raised.value.status_code == 500
    files, records = await _rows(factory, uid)
    assert files == [] and records == []
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []


@pytest.mark.asyncio
async def test_deleting_the_file_removes_the_record_and_the_upload(owner, tmp_path):
    factory, uid = owner
    claims = SimpleNamespace(sub=uid)
    with patch.dict(os.environ, {"UPLOAD_DIR": str(tmp_path)}):
        result = await upload_file(file=_upload(), current_user=claims)
        await delete_file(result["file_id"], current_user=claims)
    files, records = await _rows(factory, uid)
    assert files == [] and records == []


@pytest.mark.asyncio
async def test_the_database_refuses_to_delete_an_upload_under_its_record(owner, tmp_path):
    """RESTRICT, on Postgres: the route's order is what makes a delete work."""
    factory, uid = owner
    with patch.dict(os.environ, {"UPLOAD_DIR": str(tmp_path)}):
        result = await upload_file(file=_upload(), current_user=SimpleNamespace(sub=uid))
    async with factory() as s:
        with pytest.raises(Exception) as raised:
            await s.execute(
                text("DELETE FROM uploaded_files WHERE id = :id"), {"id": result["file_id"]}
            )
        assert "fk_documents_uploaded_file_id" in str(raised.value)
        await s.rollback()
