"""2813: ``documents`` becomes the one record of every document Piper holds.

Follows b2651split. Epic 2553 (D1), shape ruled by Arch on 2026-12-24 (mail
01MAN73QGNMMTT0GCH3P9PHDK9). Until now a row existed only for a document in the index.
After this, every upload and every saved output has a row too, linked to it.

What it does, in order:

1. Adds the columns: ``source_kind``, ``uploaded_file_id``, ``artifact_id``,
   ``content_sha256``, ``connector``, ``external_item_id``, ``external_version``.
2. Lets ``chromadb_base_id`` be null (a document that is not in the index has none). It
   stays unique among the rows that have one.
3. Marks every existing row ``operator`` (they were written by the operator CLI, which
   issue 2564 deleted).
4. Adds one row for every upload (``uploaded``) and one for every saved output whose
   owner is a user (``generated``). ``artifacts.owner_id`` is text with no foreign key,
   so a saved output whose owner matches no user is counted and skipped, never guessed.
   The count is logged: a number, no ids.
5. Makes ``source_kind`` NOT NULL, and adds the links' foreign keys (RESTRICT), their
   unique constraints, the index on ``content_sha256`` and the check constraint tying a
   kind to its link.

What it does not copy: a document's name. ``title`` stays null on the new rows; the
name lives on the upload or the saved output, which the row links to. ``content_sha256``
stays null on backfilled rows (a migration does not read file bytes); new uploads set it.

The new rows are never global: ``is_global_pm_domain`` is false on every one.

Postgres only. Nothing in the index collection changes.

Downgrade deletes every row that has no ``chromadb_base_id`` (the rows this revision and
later uploads added), then drops what the upgrade added and restores NOT NULL. Existing
index rows are left as they were.

Revision ID: c2813docrec
Revises: b2651split
Create Date: 2026-12-24
"""

import logging

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "c2813docrec"
down_revision = "b2651split"
branch_labels = None
depends_on = None

logger = logging.getLogger("alembic.runtime.migration")

# The same text as services.database.models.DOCUMENT_KIND_LINKS_CHECK; a test compares
# the two, so the model and the migration cannot drift apart.
KIND_LINKS_CHECK = (
    "(source_kind = 'uploaded' AND uploaded_file_id IS NOT NULL AND artifact_id IS NULL) "
    "OR (source_kind = 'generated' AND artifact_id IS NOT NULL AND uploaded_file_id IS NULL) "
    "OR (source_kind IN ('operator', 'federated') "
    "AND uploaded_file_id IS NULL AND artifact_id IS NULL)"
)

BACKFILL_UPLOADS = """
    INSERT INTO documents
        (id, owner_id, is_global_pm_domain, source_kind, uploaded_file_id,
         created_at, updated_at)
    SELECT gen_random_uuid(), f.owner_id::uuid, false, 'uploaded', f.id,
           COALESCE(f.upload_time, now()), now()
    FROM uploaded_files f
"""

# The join is the owner check: a saved output whose owner text matches no user's id gets
# no row.
BACKFILL_SAVED_OUTPUTS = """
    INSERT INTO documents
        (id, owner_id, is_global_pm_domain, source_kind, artifact_id,
         created_at, updated_at)
    SELECT gen_random_uuid(), u.id, false, 'generated', a.id,
           COALESCE(a.created_at, now()), now()
    FROM artifacts a
    JOIN users u ON u.id::text = a.owner_id
"""

COUNT_SKIPPED_SAVED_OUTPUTS = """
    SELECT count(*) FROM artifacts a
    WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.id::text = a.owner_id)
"""


def upgrade() -> None:
    op.add_column("documents", sa.Column("source_kind", sa.String(length=20), nullable=True))
    op.add_column("documents", sa.Column("uploaded_file_id", sa.String(), nullable=True))
    op.add_column("documents", sa.Column("artifact_id", sa.String(), nullable=True))
    op.add_column("documents", sa.Column("content_sha256", sa.String(length=64), nullable=True))
    op.add_column("documents", sa.Column("connector", sa.String(length=50), nullable=True))
    op.add_column("documents", sa.Column("external_item_id", sa.String(length=500), nullable=True))
    op.add_column("documents", sa.Column("external_version", sa.String(length=255), nullable=True))
    op.alter_column(
        "documents", "chromadb_base_id", existing_type=sa.String(length=255), nullable=True
    )

    conn = op.get_bind()
    conn.execute(sa.text("UPDATE documents SET source_kind = 'operator'"))
    uploads = conn.execute(sa.text(BACKFILL_UPLOADS)).rowcount
    saved = conn.execute(sa.text(BACKFILL_SAVED_OUTPUTS)).rowcount
    skipped = conn.execute(sa.text(COUNT_SKIPPED_SAVED_OUTPUTS)).scalar()
    # Counts only: no id, owner or name of any row.
    logger.info(
        "2813 backfill: %s upload rows, %s saved-output rows, "
        "%s saved outputs skipped (owner is not a user)",
        uploads,
        saved,
        skipped,
    )

    op.alter_column("documents", "source_kind", existing_type=sa.String(length=20), nullable=False)
    op.create_unique_constraint("uq_documents_uploaded_file_id", "documents", ["uploaded_file_id"])
    op.create_unique_constraint("uq_documents_artifact_id", "documents", ["artifact_id"])
    op.create_foreign_key(
        "fk_documents_uploaded_file_id",
        "documents",
        "uploaded_files",
        ["uploaded_file_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_documents_artifact_id",
        "documents",
        "artifacts",
        ["artifact_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_documents_content_sha256", "documents", ["content_sha256"], unique=False)
    op.create_check_constraint("ck_documents_kind_links", "documents", KIND_LINKS_CHECK)


def downgrade() -> None:
    op.drop_constraint("ck_documents_kind_links", "documents", type_="check")
    op.drop_index("ix_documents_content_sha256", table_name="documents")
    op.drop_constraint("fk_documents_artifact_id", "documents", type_="foreignkey")
    op.drop_constraint("fk_documents_uploaded_file_id", "documents", type_="foreignkey")
    op.drop_constraint("uq_documents_artifact_id", "documents", type_="unique")
    op.drop_constraint("uq_documents_uploaded_file_id", "documents", type_="unique")

    # A row with no base id did not exist before this revision and cannot exist after the
    # column is NOT NULL again.
    op.get_bind().execute(sa.text("DELETE FROM documents WHERE chromadb_base_id IS NULL"))
    op.alter_column(
        "documents", "chromadb_base_id", existing_type=sa.String(length=255), nullable=False
    )

    op.drop_column("documents", "external_version")
    op.drop_column("documents", "external_item_id")
    op.drop_column("documents", "connector")
    op.drop_column("documents", "content_sha256")
    op.drop_column("documents", "artifact_id")
    op.drop_column("documents", "uploaded_file_id")
    op.drop_column("documents", "source_kind")
