"""Issues 2813 and 2814: ``documents`` is the one record of every document Piper holds.

Arch's rulings of 2026-12-24 (mail 01MAN73QGNMMTT0GCH3P9PHDK9), each pinned here:

- every upload and every saved output gets a row, written with it or not at all;
- a new row is never global and is not in the index;
- the kind and the link agree, or the database refuses the row;
- each reader of the index keeps the rows it had: only a row with a base id;
- a record is deleted before the upload or saved output it links to (RESTRICT);
- every place that constructs an upload or saved-output row is known.

In-memory SQLite with foreign keys switched on, so RESTRICT is the database's refusal
here too. The Postgres side (the migration, its backfill, the same refusals) was run on
a scratch database; the erase round trip covers the erase order on Postgres.
"""

from __future__ import annotations

import ast
import importlib.util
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

from services.account_data import owner_inventory  # noqa: E402
from services.database.models import (  # noqa: E402
    DOCUMENT_KIND_LINKS_CHECK,
    DOCUMENT_SOURCE_KINDS,
    ArtifactDB,
    DocumentDB,
    UploadedFileDB,
)
from services.database.repositories import ArtifactRepository  # noqa: E402
from services.domain.models import Artifact, ArtifactSourceType, UploadedFile  # noqa: E402
from services.repositories.document_repository import DocumentRepository  # noqa: E402
from services.repositories.file_repository import FileRepository  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
OWNER = "00000000-0000-4000-8000-0000000000a1"
OTHER = "00000000-0000-4000-8000-0000000000b2"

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
        # ``users`` and ``uploaded_files`` use Postgres's UUID type, which SQLite cannot
        # create, so the two parents are made by hand with the columns the code writes.
        # ``artifacts`` and ``documents`` come from the models, with documents' real
        # foreign keys and check constraint.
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


def _saved_output(aid: str = "art-1", owner: str = OWNER) -> Artifact:
    return Artifact(
        id=aid,
        content="A saved summary.",
        source_type=ArtifactSourceType.GENERATED,
        owner_id=owner,
        created_at=datetime(2026, 12, 24, 10, 0, 0),
        updated_at=datetime(2026, 12, 24, 10, 0, 0),
    )


def _upload(fid: str = "file-1", owner: str = OWNER) -> UploadedFile:
    return UploadedFile(id=fid, owner_id=owner, filename="notes.txt", file_type="text/plain")


async def _add_upload_row(session, fid: str = "file-1", owner: str = OWNER) -> None:
    session.add(UploadedFileDB(id=fid, owner_id=owner, filename="notes.txt"))
    await session.flush()


async def _records(session) -> list:
    return list((await session.execute(select(DocumentDB))).scalars().all())


# --- the kind and the link agree ----------------------------------------------------------


def _migration():
    path = REPO / "alembic/versions/c2813docrec_one_document_record.py"
    spec = importlib.util.spec_from_file_location("c2813docrec", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_model_and_the_migration_carry_the_same_check():
    assert _migration().KIND_LINKS_CHECK == DOCUMENT_KIND_LINKS_CHECK


def test_the_check_names_every_kind_and_no_other():
    for kind in DOCUMENT_SOURCE_KINDS:
        assert f"'{kind}'" in DOCUMENT_KIND_LINKS_CHECK
    assert DOCUMENT_SOURCE_KINDS == ("uploaded", "generated", "federated", "operator")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind, upload, saved",
    [
        ("uploaded", None, None),  # an uploaded record with no upload
        ("uploaded", "file-1", "art-1"),  # both links
        ("generated", None, None),  # a generated record with no saved output
        ("generated", "file-1", None),  # the wrong link
        ("operator", "file-1", None),  # an operator record never links
        ("operator", None, "art-1"),
        ("federated", "file-1", None),  # nor does a connector's document
        ("federated", None, "art-1"),
        ("something-else", None, None),  # not a kind
    ],
)
async def test_a_record_whose_kind_and_link_disagree_is_refused(session, kind, upload, saved):
    await _add_upload_row(session)
    session.add(ArtifactDB.from_domain(_saved_output()))
    await session.flush()
    session.add(
        DocumentDB(
            owner_id=uuid.UUID(OWNER),
            source_kind=kind,
            uploaded_file_id=upload,
            artifact_id=saved,
        )
    )
    with pytest.raises(IntegrityError):
        await session.flush()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind, upload, saved",
    [
        ("uploaded", "file-1", None),
        ("generated", None, "art-1"),
        ("operator", None, None),
        ("federated", None, None),
    ],
)
async def test_a_record_whose_kind_and_link_agree_is_taken(session, kind, upload, saved):
    await _add_upload_row(session)
    session.add(ArtifactDB.from_domain(_saved_output()))
    await session.flush()
    session.add(
        DocumentDB(
            owner_id=uuid.UUID(OWNER),
            source_kind=kind,
            uploaded_file_id=upload,
            artifact_id=saved,
        )
    )
    await session.flush()
    assert len(await _records(session)) == 1


@pytest.mark.asyncio
async def test_one_upload_has_at_most_one_record(session):
    await _add_upload_row(session)
    repo = DocumentRepository(session)
    await repo.record_upload("file-1", OWNER)
    with pytest.raises(IntegrityError):
        await repo.record_upload("file-1", OWNER)


# --- each reader keeps the rows it had ----------------------------------------------------


async def _indexed_and_unindexed(session) -> None:
    """One indexed row of the owner's, one global indexed row, and three rows not in the
    index: the owner's upload, the owner's saved output and a global row with no base id."""
    repo = DocumentRepository(session)
    await repo.upsert_document("pdf_mine", owner_id=OWNER, title="Mine")
    await repo.upsert_document("pdf_shared", owner_id=OTHER, is_global_pm_domain=True)
    await _add_upload_row(session)
    await repo.record_upload("file-1", OWNER)
    session.add(ArtifactDB.from_domain(_saved_output()))
    await session.flush()
    await repo.record_saved_output("art-1", OWNER)
    session.add(
        DocumentDB(owner_id=uuid.UUID(OWNER), source_kind="federated", is_global_pm_domain=True)
    )
    await session.flush()


@pytest.mark.asyncio
async def test_the_readable_base_ids_are_the_indexed_rows_only(session):
    await _indexed_and_unindexed(session)
    repo = DocumentRepository(session)
    assert await repo.get_readable_base_ids(OWNER) == {"pdf_mine", "pdf_shared"}
    # No account: the global rows, and never a None for the global row that has no base id.
    assert await repo.get_readable_base_ids(None) == {"pdf_shared"}
    assert await repo.get_readable_base_ids(OTHER) == {"pdf_shared"}


@pytest.mark.asyncio
async def test_the_owner_list_is_the_indexed_rows_only(session):
    """The Radar feed's source. Uploads and saved outputs are not in it: showing them
    there is a product decision nobody has made."""
    await _indexed_and_unindexed(session)
    rows = await DocumentRepository(session).list_for_owner(OWNER)
    assert [row.chromadb_base_id for row in rows] == ["pdf_mine"]


def test_the_erase_scripts_index_read_takes_only_rows_with_a_base_id():
    """``chroma_base_ids`` hands its result to the index delete; a None there is a row that
    was never in the index. (Postgres-only SQL, so the statement's text is what is pinned;
    the erase round trip runs it.)"""
    source = (REPO / "scripts/erase_user.py").read_text()
    tree = ast.parse(source)
    func = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "chroma_base_ids"
    )
    statement = " ".join(
        n.value for n in ast.walk(func) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    )
    assert "FROM documents" in statement
    assert "chromadb_base_id IS NOT NULL" in statement


# --- a new record ------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_an_uploads_record_is_never_global_and_not_in_the_index(session):
    await _add_upload_row(session)
    row = await DocumentRepository(session).record_upload("file-1", OWNER, content_sha256="ab" * 32)
    assert row.source_kind == "uploaded"
    assert row.uploaded_file_id == "file-1" and row.artifact_id is None
    assert row.is_global_pm_domain is False
    assert row.chromadb_base_id is None
    assert row.title is None  # the name lives on the upload, not in a copy here
    assert row.content_sha256 == "ab" * 32
    assert str(row.owner_id) == OWNER


@pytest.mark.asyncio
async def test_a_saved_outputs_record_is_never_global_and_not_in_the_index(session):
    await ArtifactRepository(session).add(_saved_output())
    (row,) = await _records(session)
    assert row.source_kind == "generated"
    assert row.artifact_id == "art-1" and row.uploaded_file_id is None
    assert row.is_global_pm_domain is False
    assert row.chromadb_base_id is None
    assert row.title is None
    assert str(row.owner_id) == OWNER


@pytest.mark.asyncio
async def test_a_row_written_by_base_id_alone_is_an_operators(session):
    row = await DocumentRepository(session).upsert_document("pdf_x", owner_id=OWNER)
    assert row.source_kind == "operator"


# --- written together or not at all -------------------------------------------------------


@pytest.mark.asyncio
async def test_a_saved_output_whose_record_cannot_be_written_is_not_saved(session):
    """An owner that is not a user's id cannot own a record, so the save is refused whole."""
    with pytest.raises(ValueError):
        await ArtifactRepository(session).add(_saved_output(owner="not-a-user-id"))
    await session.rollback()
    assert (await session.execute(select(ArtifactDB))).scalars().all() == []
    assert await _records(session) == []


@pytest.mark.asyncio
async def test_a_saved_output_and_its_record_are_both_written(session):
    await ArtifactRepository(session).add(_saved_output())
    await session.rollback()  # nothing was left uncommitted
    assert len((await session.execute(select(ArtifactDB))).scalars().all()) == 1
    assert len(await _records(session)) == 1


@pytest.mark.asyncio
async def test_the_file_repositorys_save_writes_the_record_in_the_callers_transaction(session):
    await FileRepository(session).save_file_metadata(_upload())
    (row,) = await _records(session)
    assert row.source_kind == "uploaded" and row.uploaded_file_id == "file-1"
    await session.rollback()  # the caller owns the transaction: undo it and both are gone
    assert (await session.execute(select(UploadedFileDB))).scalars().all() == []
    assert await _records(session) == []


# --- the record goes first ----------------------------------------------------------------


@pytest.mark.asyncio
async def test_an_upload_cannot_be_deleted_while_its_record_stands(session):
    await FileRepository(session).save_file_metadata(_upload())
    await session.commit()
    with pytest.raises(IntegrityError):
        await session.execute(text("DELETE FROM uploaded_files WHERE id = 'file-1'"))
    await session.rollback()


@pytest.mark.asyncio
async def test_a_saved_output_cannot_be_deleted_while_its_record_stands(session):
    await ArtifactRepository(session).add(_saved_output())
    with pytest.raises(IntegrityError):
        await session.execute(text("DELETE FROM artifacts WHERE id = 'art-1'"))
    await session.rollback()


@pytest.mark.asyncio
async def test_the_file_repositorys_delete_removes_the_record_then_the_upload(session):
    repo = FileRepository(session)
    await repo.save_file_metadata(_upload())
    await session.commit()
    assert await repo.delete_file("file-1", owner_id=OWNER) is True
    await session.commit()
    assert (await session.execute(select(UploadedFileDB))).scalars().all() == []
    assert await _records(session) == []


@pytest.mark.asyncio
async def test_the_saved_output_delete_removes_the_record_then_the_saved_output(session):
    repo = ArtifactRepository(session)
    await repo.add(_saved_output())
    assert await repo.delete("art-1", owner_id=OWNER) is True
    assert (await session.execute(select(ArtifactDB))).scalars().all() == []
    assert await _records(session) == []


@pytest.mark.asyncio
async def test_a_refused_delete_leaves_the_record(session):
    repo = ArtifactRepository(session)
    await repo.add(_saved_output())
    assert await repo.delete("art-1", owner_id=OTHER) is False
    assert len(await _records(session)) == 1


@pytest.mark.asyncio
async def test_deleting_a_record_hands_back_its_base_id(session):
    """An upload's record has none today. When D3 indexes uploads it will, and the delete
    path needs it to clear the chunks (issue 2816)."""
    await _add_upload_row(session)
    repo = DocumentRepository(session)
    row = await repo.record_upload("file-1", OWNER)
    assert await repo.delete_for_upload("file-1", OWNER) is None
    assert await repo.delete_for_upload("file-1", OWNER) is None  # no row: nothing to do
    await _add_upload_row(session, fid="file-2")
    row = await repo.record_upload("file-2", OWNER)
    row.chromadb_base_id = "doc_abc"
    await session.flush()
    # The record is found by its link and its owner together: another account's id finds
    # nothing, and neither does an owner that is not a user's id.
    assert await repo.delete_for_upload("file-2", OTHER) is None
    assert await repo.delete_for_upload("file-2", "not-a-user-id") is None
    assert len(await _records(session)) == 1
    assert await repo.delete_for_upload("file-2", OWNER) == "doc_abc"


# --- the erase plan ------------------------------------------------------------------------


def test_the_erase_plan_deletes_records_before_what_they_link_to():
    order = [step.table for step in owner_inventory.PLAN]
    assert order.count("documents") == 1
    assert order.index("documents") < order.index("artifacts")
    assert order.index("documents") < order.index("uploaded_files")


def test_the_erase_plan_finds_a_persons_records_through_their_uploads_and_saved_outputs():
    (step,) = [s for s in owner_inventory.PLAN if s.table == "documents"]
    assert "owner_id::text = :uid" in step.where
    assert "artifact_id IN (SELECT id FROM artifacts WHERE owner_id::text = :uid)" in step.where
    assert (
        "uploaded_file_id IN (SELECT id FROM uploaded_files WHERE owner_id::text = :uid)"
        in step.where
    )


# --- every write site is known -------------------------------------------------------------

# file -> how many times it constructs an upload row or a saved-output row. Each one writes
# the document record beside it (issue 2814). A new site fails this test until it does too
# and is listed here.
ROW_CONSTRUCTION_SITES = {
    "services/database/repositories.py": 1,  # ArtifactRepository.add
    "services/repositories/file_repository.py": 1,  # FileRepository.save_file_metadata
    "web/api/routes/files.py": 1,  # POST /api/v1/files/upload
}
ROW_CLASSES = {"UploadedFileDB", "ArtifactDB"}
SCANNED_ROOTS = ("services", "web", "scripts", "cli", "main.py")


def _constructions(tree: ast.AST) -> int:
    """Calls of ``UploadedFileDB(...)``, ``ArtifactDB(...)`` or either's ``from_domain``."""
    found = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "from_domain":
            func = func.value
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
        if name in ROW_CLASSES:
            found += 1
    return found


def _python_files():
    for root in SCANNED_ROOTS:
        path = REPO / root
        if path.is_file():
            yield path
        else:
            yield from sorted(path.rglob("*.py"))


def test_every_place_that_constructs_an_upload_or_saved_output_row_is_listed():
    found = {}
    for path in _python_files():
        rel = path.relative_to(REPO).as_posix()
        if rel == "services/database/models.py":
            continue  # the classes' own from_domain bodies build the row they return
        count = _constructions(ast.parse(path.read_text()))
        if count:
            found[rel] = count
    assert found == ROW_CONSTRUCTION_SITES


def test_each_listed_site_writes_the_record():
    for rel in ROW_CONSTRUCTION_SITES:
        source = (REPO / rel).read_text()
        assert "record_upload(" in source or "record_saved_output(" in source, rel


def test_the_census_would_see_a_new_site():
    """Fail once: a file that builds a row and is not in the list is found."""
    tree = ast.parse("row = UploadedFileDB(id='x')\nother = ArtifactDB.from_domain(a)\n")
    assert _constructions(tree) == 2
