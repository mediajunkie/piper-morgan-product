"""#1401 durable uploads + #1450 download decrypt.

Three properties pinned:
- ``get_upload_base()`` reads UPLOAD_DIR at call time (hosted deploys point it
  at the Fly volume; local dev keeps the relative ``uploads/`` default), and
  ``save_file_to_storage`` writes under it.
- ``download_file`` reads through the #1306 decrypt seam (#1450: FileResponse
  streamed raw disk bytes — PMENC1: ciphertext on any key-bearing deploy).
- ``download_file`` on a DB row whose bytes are gone (pre-volume upload wiped
  by a deploy) returns an honest 410 with a re-upload message, not a confusing
  404/500 (the #1401 read-side AC).

Download tests are DB-backed on the dev Postgres (B15/#1421 house pattern):
real users + uploaded_files rows, route function called directly.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.file_context.storage import (
    get_upload_base,
    save_file_to_storage,
    write_file_to_storage,
)
from tests.db_url import local_db_url
from web.api.routes.files import download_file

_DB_URL = local_db_url()

# Any 32-byte urlsafe-b64 key is a valid FieldEncryptionService master key.
_TEST_KEY = "x" * 43 + "="


class TestGetUploadBase:
    def test_default_is_relative_uploads(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("UPLOAD_DIR", None)
            assert get_upload_base() == Path("uploads")

    def test_env_override_wins(self):
        with patch.dict(os.environ, {"UPLOAD_DIR": "/data/uploads"}):
            assert get_upload_base() == Path("/data/uploads")

    @pytest.mark.asyncio
    async def test_save_writes_under_env_base(self, tmp_path):
        base = tmp_path / "vol" / "uploads"
        with patch.dict(os.environ, {"UPLOAD_DIR": str(base)}):
            stored = await save_file_to_storage(b"hello volume", filename="probe.txt")
        assert Path(stored).is_file()
        assert Path(stored).parent == base  # created parents included


@pytest.fixture
async def file_owner():
    """One user row; yields (factory, user_id); cleans up rows it made."""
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
                "u": f"f1401_{uid[:8]}",
                "e": f"f1401_{uid[:8]}@test.example.com",
                "now": now,
            },
        )
        await s.commit()
    try:
        yield factory, uid
    finally:
        async with factory() as s:
            # Issue 2813: a document record links to its upload with RESTRICT, so the
            # person's records go before their uploads.
            await s.execute(
                text("DELETE FROM documents WHERE owner_id = CAST(:u AS uuid)"), {"u": uid}
            )
            await s.execute(
                text("DELETE FROM uploaded_files WHERE owner_id = CAST(:u AS uuid)"), {"u": uid}
            )
            await s.execute(text("DELETE FROM users WHERE id = :u"), {"u": uid})
            await s.commit()
        await engine.dispose()


async def _insert_file_row(factory, uid: str, storage_path: str, filename: str) -> str:
    fid = f"file_{uuid4().hex[:12]}"
    async with factory() as s:
        await s.execute(
            text(
                "INSERT INTO uploaded_files (id, owner_id, filename, file_type, "
                "file_size, storage_path, upload_time) "
                "VALUES (:id, CAST(:o AS uuid), :fn, 'text/plain', 12, :sp, :now)"
            ),
            {
                "id": fid,
                "o": uid,
                "fn": filename,
                "sp": storage_path,
                "now": datetime.now(timezone.utc),
            },
        )
        await s.commit()
    return fid


class TestDownloadFile:
    @pytest.mark.asyncio
    async def test_download_decrypts_at_rest_ciphertext(self, file_owner, tmp_path):
        """#1450: with a master key set, disk holds PMENC1: ciphertext but the
        download must return the user's original bytes."""
        factory, uid = file_owner
        plaintext = b"the original document body"
        blob = tmp_path / "doc.txt"
        with patch.dict(os.environ, {"ENCRYPTION_MASTER_KEY": _TEST_KEY}):
            write_file_to_storage(blob, plaintext)
            assert blob.read_bytes().startswith(b"PMENC1:")  # really encrypted at rest
            fid = await _insert_file_row(factory, uid, str(blob), "doc.txt")
            request = SimpleNamespace(state=SimpleNamespace(user_id=uid, is_admin=False))
            resp = await download_file(fid, request=request)
        assert resp.body == plaintext
        assert 'filename="doc.txt"' in resp.headers["content-disposition"]

    @pytest.mark.asyncio
    async def test_missing_blob_is_honest_410(self, file_owner):
        """#1401 read-side AC: row survived, bytes didn't — say so plainly."""
        factory, uid = file_owner
        fid = await _insert_file_row(factory, uid, "uploads/ghost/20260701_gone.txt", "gone.txt")
        request = SimpleNamespace(state=SimpleNamespace(user_id=uid, is_admin=False))
        with pytest.raises(HTTPException) as exc:
            await download_file(fid, request=request)
        assert exc.value.status_code == 410
        assert "upload it again" in exc.value.detail


class TestUploadStorageFailureHonest1656:
    """#1656: on Fly, the root-owned /data mount made the upload route's own
    mkdir raise EACCES for the non-root app user — every upload 500'd, and
    the mkdir living OUTSIDE the storage try made the error the generic
    'Failed to upload file' instead of the honest storage failure. These pin:
    (a) an unwritable upload base surfaces as the HONEST storage 500, and
    (b) the boot-time probe detects the condition the same way the route
    hits it."""

    @pytest.mark.asyncio
    async def test_unwritable_upload_base_is_honest_storage_500(self, tmp_path):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            pytest.skip("running as root — chmod 555 cannot deny writes")
        import io

        from starlette.datastructures import Headers, UploadFile

        from web.api.routes.files import upload_file

        denied = tmp_path / "rootonly"
        denied.mkdir()
        denied.chmod(0o555)  # the Fly condition: parent exists, not writable
        try:
            upload = UploadFile(
                file=io.BytesIO(b"# hello\n"),
                filename="doc.md",
                headers=Headers({"content-type": "text/markdown"}),
            )
            claims = SimpleNamespace(sub=str(uuid4()))
            with patch.dict(os.environ, {"UPLOAD_DIR": str(denied / "uploads")}):
                with pytest.raises(HTTPException) as exc:
                    await upload_file(file=upload, current_user=claims)
            assert exc.value.status_code == 500
            assert exc.value.detail == "Failed to save file to storage"
        finally:
            denied.chmod(0o755)

    def test_probe_reports_writable_base(self, tmp_path):
        from services.file_context.storage import check_upload_base_writable

        base = tmp_path / "vol" / "uploads"  # doesn't exist yet — probe creates
        with patch.dict(os.environ, {"UPLOAD_DIR": str(base)}):
            ok, message = check_upload_base_writable()
        assert ok is True
        assert str(base) in message
        assert list(base.iterdir()) == []  # probe file removed

    def test_probe_reports_unwritable_base_loudly(self, tmp_path):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            pytest.skip("running as root — chmod 555 cannot deny writes")
        from services.file_context.storage import check_upload_base_writable

        denied = tmp_path / "rootonly"
        denied.mkdir()
        denied.chmod(0o555)
        try:
            with patch.dict(os.environ, {"UPLOAD_DIR": str(denied / "uploads")}):
                ok, message = check_upload_base_writable()
            assert ok is False
            assert "NOT WRITABLE" in message
            assert "every file upload will fail" in message
        finally:
            denied.chmod(0o755)


class TestProbePhaseIsAudibleOnBothChannels1662:
    """#1662: the v60 boot log showed no 'Upload storage' line although the
    probe ran — print() is block-buffered under Fly (no tty), so the line sat
    in a chunk the log window didn't retain. The phase now emits on BOTH
    channels: a flushed print (the human transcript) and the structured logger
    (stderr, never buffered, greppable by key). Pinned at the phase, through
    the real StartupManager phase list membership, not just the helper."""

    @pytest.mark.asyncio
    async def test_phase_prints_flushed_and_logs_structured_when_writable(self, tmp_path, capsys):
        from types import SimpleNamespace
        from unittest.mock import patch as _patch

        from web.startup import UploadStorageProbePhase

        app = SimpleNamespace(state=SimpleNamespace())
        base = tmp_path / "vol" / "uploads"
        with patch.dict(os.environ, {"UPLOAD_DIR": str(base)}):
            with _patch("web.startup.logger") as log:
                await UploadStorageProbePhase.startup(app)
        assert app.state.upload_dir_writable is True
        assert "✅ Upload storage:" in capsys.readouterr().out
        log.info.assert_called_once()
        assert log.info.call_args.args[0] == "upload_dir_writable"

    @pytest.mark.asyncio
    async def test_phase_logs_error_when_unwritable(self, tmp_path, capsys):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            pytest.skip("running as root — chmod 555 cannot deny writes")
        from types import SimpleNamespace
        from unittest.mock import patch as _patch

        from web.startup import UploadStorageProbePhase

        app = SimpleNamespace(state=SimpleNamespace())
        denied = tmp_path / "rootonly"
        denied.mkdir()
        denied.chmod(0o555)
        try:
            with patch.dict(os.environ, {"UPLOAD_DIR": str(denied / "uploads")}):
                with _patch("web.startup.logger") as log:
                    await UploadStorageProbePhase.startup(app)
            assert app.state.upload_dir_writable is False
            assert "🔴 Upload storage:" in capsys.readouterr().out
            log.error.assert_called_once()
        finally:
            denied.chmod(0o755)

    def test_phase_is_in_the_real_boot_sequence(self):
        """The wiring the issue doubted: the phase is in StartupManager.phases,
        the list the app's lifespan actually runs (web/app.py → lifespan)."""
        from types import SimpleNamespace

        from web.startup import StartupManager, UploadStorageProbePhase

        assert UploadStorageProbePhase in StartupManager(SimpleNamespace()).phases

    def test_image_runs_python_unbuffered(self):
        """The systemic half: every boot-phase print() lands in order and in the
        window, not in a late-flushed chunk."""
        dockerfile = (Path(__file__).resolve().parents[4] / "Dockerfile").read_text()
        assert "ENV PYTHONUNBUFFERED=1" in dockerfile
