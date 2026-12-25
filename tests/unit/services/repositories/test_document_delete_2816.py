"""Issue 2816: deleting a document removes its record, its chunks and its bytes.

Arch's ruling of 2026-12-24 (mail 01MAN73QGNMMTT0GCH3P9PHDK9) and HOST's custody
conditions (01MAQC4XDRTFDHR5BVNGXJ5RS1), each pinned here:

- one path deletes an upload or a saved output, and it takes the record and the chunks;
- a step that fails raises, and after the caller's rollback the rows are still there;
- the base id question fails closed: unanswered, no chunk is deleted;
- chunks go only when no other row holds their base id;
- nothing else in the code calls the record-only delete.

In-memory SQLite with foreign keys on, as in ``test_document_record_2813.py`` (which also
holds the tests that the database refuses a delete of an upload or saved-output row under
its record). The index is a fake with the two calls a delete makes, except the last
tests, which open a real store in a temporary folder.
"""

from __future__ import annotations

import ast
import uuid
from datetime import datetime
from pathlib import Path

import pytest
import pytest_asyncio

aiosqlite = pytest.importorskip("aiosqlite")

from sqlalchemy import event, select, text  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from services.database.models import ArtifactDB, DocumentDB, UploadedFileDB  # noqa: E402
from services.database.repositories import ArtifactRepository  # noqa: E402
from services.repositories import document_delete  # noqa: E402
from services.repositories.document_chunk_index import (  # noqa: E402
    COLLECTION,
    STORE_FILE,
    ChunkIndex,
    base_id_of,
    open_chunk_index,
)
from services.repositories.document_delete import (  # noqa: E402
    DocumentBytesNotDeleted,
    DocumentChunksNotDeleted,
    delete_saved_output,
    delete_upload,
    may_delete_chunks,
)
from services.repositories.document_repository import DocumentRepository  # noqa: E402
from services.repositories.file_repository import FileRepository  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
OWNER = "00000000-0000-4000-8000-0000000000a1"
OTHER = "00000000-0000-4000-8000-0000000000b2"
BASE = "pdf_ab12cd34"

UPLOADED_FILES_DDL = """
    CREATE TABLE uploaded_files (
        id VARCHAR PRIMARY KEY,
        owner_id VARCHAR NOT NULL,
        filename VARCHAR(500) NOT NULL,
        file_type VARCHAR(255),
        file_size INTEGER,
        storage_path VARCHAR(1000),
        upload_time DATETIME,
        last_referenced DATETIME,
        reference_count INTEGER,
        file_metadata JSON
    )
"""


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    @event.listens_for(engine.sync_engine, "connect")
    def _foreign_keys_on(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    async with engine.begin() as conn:
        await conn.execute(text("CREATE TABLE users (id CHAR(36) PRIMARY KEY)"))
        await conn.execute(text(UPLOADED_FILES_DDL))
        for table in (ArtifactDB.__table__, DocumentDB.__table__):
            await conn.run_sync(lambda sc, t=table: t.create(sc, checkfirst=True))
        for uid in (OWNER, OTHER):
            await conn.execute(text("INSERT INTO users (id) VALUES (:id)"), {"id": uid})
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as s:
        yield s
    await engine.dispose()


class FakeCollection:
    """The two calls a delete makes on the index."""

    def __init__(self, ids, fail_delete: bool = False):
        self.ids = list(ids)
        self.fail_delete = fail_delete

    def get(self, include):
        return {"ids": list(self.ids)}

    def delete(self, ids):
        if self.fail_delete:
            raise RuntimeError("the index is not answering")
        self.ids = [i for i in self.ids if i not in set(ids)]


def _opener(collection):
    return lambda: ChunkIndex(collection)


def _never_opened():
    raise AssertionError("a document with no base id has no chunks; the index is not opened")


async def _an_upload(session, tmp_path, *, base_id=BASE, fid="file-1"):
    """An upload with bytes on disk and its record, committed. Returns (row, bytes path)."""
    stored = tmp_path / f"{fid}.bin"
    stored.write_bytes(b"made-up bytes")
    row = UploadedFileDB(id=fid, owner_id=OWNER, filename="notes.txt", storage_path=str(stored))
    session.add(row)
    await session.flush()
    record = await DocumentRepository(session).record_upload(fid, OWNER)
    record.chromadb_base_id = base_id
    await session.commit()
    return row, stored


async def _a_saved_output(session, *, base_id=BASE, aid="art-1"):
    now = datetime(2026, 12, 25, 10, 0, 0)
    row = ArtifactDB(
        id=aid,
        content="A saved summary.",
        source_type="generated",
        owner_id=OWNER,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    await session.flush()
    record = await DocumentRepository(session).record_saved_output(aid, OWNER)
    record.chromadb_base_id = base_id
    await session.commit()
    return row


async def _count(session, model) -> int:
    return len(list((await session.execute(select(model))).scalars().all()))


# --- what a delete removes ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_deleting_an_upload_removes_its_record_its_chunks_and_its_bytes(session, tmp_path):
    row, stored = await _an_upload(session, tmp_path)
    index = FakeCollection([f"{BASE}_chunk_0", f"{BASE}_chunk_1", "pdf_other_chunk_0"])

    deleted = await delete_upload(session, row, open_index=_opener(index))
    await session.commit()

    assert deleted == 2
    assert index.ids == ["pdf_other_chunk_0"]  # another document's chunk is not touched
    assert await _count(session, DocumentDB) == 0
    assert await _count(session, UploadedFileDB) == 0
    assert not stored.exists()


@pytest.mark.asyncio
async def test_deleting_a_saved_output_removes_its_record_and_its_chunks(session):
    row = await _a_saved_output(session)
    index = FakeCollection([f"{BASE}_chunk_0", "pdf_other_chunk_0"])

    deleted = await delete_saved_output(session, row, open_index=_opener(index))
    await session.commit()

    assert deleted == 1
    assert index.ids == ["pdf_other_chunk_0"]
    assert await _count(session, DocumentDB) == 0
    assert await _count(session, ArtifactDB) == 0


@pytest.mark.asyncio
async def test_a_document_that_was_never_indexed_does_not_open_the_index(session, tmp_path):
    """Today's case for every upload and saved output: no base id, so no chunks to find."""
    row, stored = await _an_upload(session, tmp_path, base_id=None)

    deleted = await delete_upload(session, row, open_index=_never_opened)
    await session.commit()

    assert deleted == 0
    assert await _count(session, DocumentDB) == 0
    assert not stored.exists()


@pytest.mark.asyncio
async def test_an_indexed_document_with_no_index_on_disk_is_still_deleted(session, tmp_path):
    """A base id with no store behind it (beta has no collection): nothing to delete, no error."""
    row, _stored = await _an_upload(session, tmp_path)

    deleted = await delete_upload(session, row, open_index=lambda: None)
    await session.commit()

    assert deleted == 0
    assert await _count(session, UploadedFileDB) == 0


@pytest.mark.asyncio
async def test_an_upload_with_no_storage_path_is_deleted(session, tmp_path):
    """Issue 1436: storage_path is nullable; such a row has no bytes to remove."""
    row, stored = await _an_upload(session, tmp_path, base_id=None)
    row.storage_path = None
    await session.commit()

    await delete_upload(session, row, open_index=_never_opened)
    await session.commit()

    assert await _count(session, UploadedFileDB) == 0
    assert stored.exists()  # the row did not name it, so the delete did not look for it


# --- a step that fails leaves the rows -----------------------------------------------------


@pytest.mark.asyncio
async def test_when_the_index_cannot_delete_the_rows_and_the_bytes_stay(session, tmp_path):
    row, stored = await _an_upload(session, tmp_path)
    index = FakeCollection([f"{BASE}_chunk_0"], fail_delete=True)

    with pytest.raises(DocumentChunksNotDeleted):
        await delete_upload(session, row, open_index=_opener(index))
    await session.rollback()  # what the route's session does when the delete raises

    assert await _count(session, DocumentDB) == 1
    assert await _count(session, UploadedFileDB) == 1
    assert stored.exists()
    assert index.ids == [f"{BASE}_chunk_0"]


@pytest.mark.asyncio
async def test_when_the_index_cannot_be_opened_the_rows_stay(session, tmp_path):
    row, stored = await _an_upload(session, tmp_path)

    def broken():
        raise OSError("the store exists and cannot be read")

    with pytest.raises(DocumentChunksNotDeleted):
        await delete_upload(session, row, open_index=broken)
    await session.rollback()

    assert await _count(session, DocumentDB) == 1
    assert stored.exists()


@pytest.mark.asyncio
async def test_the_base_id_question_fails_closed(session, tmp_path, monkeypatch):
    """HOST: if "does another row hold this base id" cannot be answered, the chunks are
    kept and the delete says so. The index is never asked to delete."""
    row, stored = await _an_upload(session, tmp_path)
    index = FakeCollection([f"{BASE}_chunk_0"])

    async def unanswerable(self, base_id):
        raise RuntimeError("the database did not answer")

    monkeypatch.setattr(DocumentRepository, "count_holding_base_id", unanswerable)

    with pytest.raises(DocumentChunksNotDeleted) as raised:
        await delete_upload(session, row, open_index=_opener(index))
    await session.rollback()

    assert "none were deleted" in str(raised.value)
    assert index.ids == [f"{BASE}_chunk_0"]
    assert await _count(session, DocumentDB) == 1
    assert await _count(session, UploadedFileDB) == 1
    assert stored.exists()


@pytest.mark.asyncio
async def test_when_the_bytes_cannot_be_removed_the_rows_stay(session, tmp_path, monkeypatch):
    row, stored = await _an_upload(session, tmp_path, base_id=None)

    def refuse(self, *args, **kwargs):
        raise PermissionError("read-only volume")

    monkeypatch.setattr(Path, "unlink", refuse)

    with pytest.raises(DocumentBytesNotDeleted):
        await delete_upload(session, row, open_index=_never_opened)
    await session.rollback()

    assert await _count(session, DocumentDB) == 1
    assert await _count(session, UploadedFileDB) == 1
    assert stored.exists()


@pytest.mark.asyncio
async def test_a_saved_output_delete_that_fails_commits_nothing(session, monkeypatch):
    """Through the repository the route uses: the raise comes before its commit."""
    await _a_saved_output(session)

    def broken():
        raise OSError("the store exists and cannot be read")

    async def failing(session_, row):
        return await delete_saved_output(session_, row, open_index=broken)

    # The repository imports the service's function when it is called.
    monkeypatch.setattr(document_delete, "delete_saved_output", failing)
    with pytest.raises(DocumentChunksNotDeleted):
        await ArtifactRepository(session).delete("art-1", owner_id=OWNER)
    await session.rollback()

    assert await _count(session, ArtifactDB) == 1
    assert await _count(session, DocumentDB) == 1


# --- one base id on two rows --------------------------------------------------------------


def test_chunks_go_only_when_no_other_row_holds_the_base_id():
    assert may_delete_chunks(0) is True
    assert may_delete_chunks(1) is False
    assert may_delete_chunks(2) is False


@pytest.mark.asyncio
async def test_the_database_refuses_a_second_row_with_the_same_base_id(session, tmp_path):
    """The premise of the next test: two rows cannot hold one base id today, because the
    column is unique. If this test ever fails, the shared case below has become reachable
    through the database and must be tested through it."""
    await _an_upload(session, tmp_path)
    session.add(
        DocumentDB(owner_id=uuid.UUID(OTHER), source_kind="operator", chromadb_base_id=BASE)
    )
    with pytest.raises(IntegrityError):
        await session.flush()
    await session.rollback()


@pytest.mark.asyncio
async def test_two_rows_on_one_base_id_the_first_delete_keeps_the_chunks(
    session, tmp_path, monkeypatch
):
    """Arch (2026-12-24): an old base id's chunks are deleted only when no other row holds
    it. The database refuses such a pair today (the test above), so the second holder is
    stood in for by the count: 1 for the first delete, 0 for the second. Deleting one
    leaves the chunks; deleting both removes them.

    Not a bug, do not "fix": a second person who ingested the same file and was refused
    the row (issue 2465) has no row. Deleting the one row removes the chunks that ingest
    also wrote. They could never read them through a scoped search, and no chunk outlives
    its only row (HOST, 2026-12-25)."""
    first, _ = await _an_upload(session, tmp_path, fid="file-1")
    second, _ = await _an_upload(session, tmp_path, base_id=None, fid="file-2")
    index = FakeCollection([f"{BASE}_chunk_0", f"{BASE}_chunk_1"])
    real = DocumentRepository.count_holding_base_id
    asked = []

    async def one_other(self, base_id):
        asked.append(base_id)
        return await real(self, base_id) + 1

    monkeypatch.setattr(DocumentRepository, "count_holding_base_id", one_other)
    assert await delete_upload(session, first, open_index=_opener(index)) == 0
    await session.commit()
    assert asked == [BASE]
    assert index.ids == [f"{BASE}_chunk_0", f"{BASE}_chunk_1"]
    assert await _count(session, UploadedFileDB) == 1  # the first upload is gone all the same

    # The other holder: the remaining row takes the base id, and nothing else holds it.
    monkeypatch.setattr(DocumentRepository, "count_holding_base_id", real)
    record = (await session.execute(select(DocumentDB))).scalar_one()
    record.chromadb_base_id = BASE
    await session.commit()
    assert await delete_upload(session, second, open_index=_opener(index)) == 2
    await session.commit()
    assert index.ids == []


@pytest.mark.asyncio
async def test_the_count_is_of_every_owners_rows(session, tmp_path):
    """Not owner-scoped: anyone's row that holds the base id keeps the chunks."""
    await _an_upload(session, tmp_path)
    repo = DocumentRepository(session)
    assert await repo.count_holding_base_id(BASE) == 1
    assert await repo.count_holding_base_id("pdf_nobody") == 0


# --- the one path -------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_file_repositorys_delete_goes_through_the_service(session, tmp_path):
    row, stored = await _an_upload(session, tmp_path, base_id=None)

    assert await FileRepository(session).delete_file("file-1", owner_id=OWNER) is True
    await session.commit()

    assert await _count(session, DocumentDB) == 0
    assert await _count(session, UploadedFileDB) == 0
    assert not stored.exists()


@pytest.mark.asyncio
async def test_the_saved_output_repositorys_delete_goes_through_the_service(session):
    await _a_saved_output(session, base_id=None)

    assert await ArtifactRepository(session).delete("art-1", owner_id=OWNER) is True

    assert await _count(session, DocumentDB) == 0
    assert await _count(session, ArtifactDB) == 0


@pytest.mark.asyncio
async def test_another_persons_saved_output_is_not_deleted(session):
    await _a_saved_output(session)
    assert await ArtifactRepository(session).delete("art-1", owner_id=OTHER) is False
    assert await _count(session, ArtifactDB) == 1
    assert await _count(session, DocumentDB) == 1


RECORD_ONLY_DELETES = {"delete_for_upload", "delete_for_saved_output", "_delete_linked"}
MAY_CALL_THEM = {
    "services/repositories/document_delete.py",  # the service
    "services/repositories/document_repository.py",  # where they are defined
}
ROOTS = ("services", "web", "scripts", "cli", "alembic")


def record_only_delete_calls(root: Path = REPO):
    found = []
    for top in ROOTS:
        for path in sorted((root / top).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if rel in MAY_CALL_THEM:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in RECORD_ONLY_DELETES
                ):
                    found.append(f"{rel}:{node.lineno} {node.func.attr}")
    return found


def test_only_the_service_deletes_a_record():
    """A caller that deletes the record itself skips the chunk step, and then nothing
    points at the chunks. Every delete of an upload or saved output goes through
    ``services/repositories/document_delete.py``."""
    assert record_only_delete_calls() == []


def test_the_census_would_see_a_direct_call(tmp_path):
    module = tmp_path / "services" / "somewhere.py"
    module.parent.mkdir(parents=True)
    module.write_text("async def f(repo):\n    await repo.delete_for_upload('a', 'b')\n")
    assert record_only_delete_calls(tmp_path) == ["services/somewhere.py:2 delete_for_upload"]


def test_the_erase_script_leaves_chunks_another_persons_row_holds():
    """Postgres-only SQL, so the statement's text is what is pinned (as for issue 2813);
    the erase round trip runs it. The read takes a base id only when no other person's
    row holds it, and it runs first in the count, before anything is erased."""
    source = (REPO / "scripts/erase_user.py").read_text()
    tree = ast.parse(source)
    func = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "chroma_base_ids"
    )
    statement = " ".join(
        n.value for n in ast.walk(func) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    )
    assert "NOT EXISTS (SELECT 1 FROM documents o" in statement
    assert "o.chromadb_base_id = d.chromadb_base_id" in statement
    assert "o.owner_id::text <> :uid" in statement
    census = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "take_census"
    )
    assert "chroma_base_ids" in ast.unparse(census)


# --- the real index -----------------------------------------------------------------------


def test_a_chunks_base_id_is_what_precedes_its_number():
    assert base_id_of("pdf_ab12_chunk_3") == "pdf_ab12"
    assert base_id_of("doc_0f8e_chunk_10") == "doc_0f8e"


def test_no_index_folder_is_no_index(tmp_path):
    assert open_chunk_index(tmp_path / "absent") is None


def test_an_empty_index_folder_is_no_index_and_nothing_is_written_to_it(tmp_path):
    """HOST (2026-12-25): opening a chromadb client on an empty folder creates a store
    there, so a delete must not open one. The folder exists and holds no index."""
    store = tmp_path / "chromadb"
    store.mkdir()

    assert open_chunk_index(store) is None
    assert list(store.iterdir()) == []


def test_a_chromadb_client_would_have_written_to_that_folder(tmp_path):
    """The premise of the test above, so it cannot pass for the wrong reason: this
    chromadb does write its store file when a client is opened on an empty folder."""
    chromadb = pytest.importorskip("chromadb")
    store = tmp_path / "chromadb"
    store.mkdir()
    chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    assert (store / STORE_FILE).is_file()


def test_opening_never_creates_a_collection(tmp_path):
    chromadb = pytest.importorskip("chromadb")
    store = tmp_path / "chromadb"
    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    assert client.list_collections() == []

    assert open_chunk_index(store) is None
    assert client.list_collections() == []


def test_a_real_index_loses_only_the_documents_chunks(tmp_path):
    chromadb = pytest.importorskip("chromadb")
    store = tmp_path / "chromadb"
    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    collection = client.create_collection(name=COLLECTION, embedding_function=None)
    ids = [f"{BASE}_chunk_0", f"{BASE}_chunk_1", f"{BASE}9_chunk_0", "pdf_other_chunk_0"]
    collection.add(
        ids=ids,
        documents=["made-up text"] * len(ids),
        embeddings=[[0.1, 0.2, 0.3]] * len(ids),
    )

    index = open_chunk_index(store)
    assert index is not None
    assert index.delete_chunks(BASE) == 2
    # A base id that only starts the same way is another document.
    assert sorted(collection.get(include=[])["ids"]) == [f"{BASE}9_chunk_0", "pdf_other_chunk_0"]
    assert index.delete_chunks(BASE) == 0
