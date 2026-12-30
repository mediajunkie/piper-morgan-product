# ADR-087: A document is one row per source, and its chunks follow the row

**Status**: ACCEPTED, 2026-12-30 (Arch). This writes down the identity rules for `documents` and its index chunks. They were ruled across D1 and 2465 (12-24 and 12-25) and built in 2813, 2814 and 2816. D3 builds on them.

- **Status:** ACCEPTED, 2026-12-30 (Arch). The rules below were already in force: ruled in decisions.log on 2026-12-24 15:45 and 19:42 and 2026-12-25 11:52 and 12:47 (mail 01MAN73QGN), and on issue 2465 (comment of 2026-12-24). This ADR collects them, as 2465's last row asked.
- **Reads with:** ADR-071 (owner_id anchoring); the D1 epic (issue 2553); issue 2465 (shared base ids); issue 2816 (delete); issue 2555 (D3b, the ingest chain); `docs/internal/architecture/current/document-implementation-map.md`.

## Context

- **Before D1, a document's identity was its index id.** The `documents` table was a thin mirror of ChromaDB. A row was keyed by `chromadb_base_id`, which was `pdf_<md5 of the bytes>` for PDFs. Two people who uploaded the same file got the same base id, and with it the same chunks. That was issue 2465: deleting one person's copy could delete the other person's chunks, and a re-ingest could move a row from one owner to another.
- **Uploads and saved outputs had no documents row at all** unless they were indexed. So "what documents does this person have" had no single answer (D1's bar: one record whatever the source).
- **The fix shaped on 12-04 was a unique key on (`owner_id`, `content_sha256`).** D1 made that key wrong: one person can upload the same file twice and should hold two documents.

## Decision

1. **One `documents` row per source.**
   - Each upload and each saved output gets exactly one row, written in the same transaction as the upload or the output.
   - The row points at its source through `uploaded_file_id` or `artifact_id`. Each of these is unique and nullable, and a check constraint (`ck_documents_kind_links`) ties `source_kind` to which link is set.
   - The source kinds are `DOCUMENT_SOURCE_KINDS`: uploaded, generated, federated, operator.
   - **A row's identity is its link, not its content.**
2. **Content is recorded, not used as a key.** `content_sha256` (the full SHA-256 of the bytes) is stored and indexed, and it is not unique. Two rows may hold the same content, for one person or for two.
3. **Every row has one owner** (`owner_id`, NOT NULL, ADR-071). New rows are never `is_global_pm_domain`. Two owners never share a row.
4. **The index link is optional and unique.**
   - `chromadb_base_id` is null for a document that isn't in the index, and unique among the rows that have one.
   - `upsert_document` refuses to move a base id to a second owner (2465).
5. **New chunk ids come from the row's own id:** `doc_<documents.id>_chunk_<i>`. So a new ingest's chunks belong to exactly one row. This is built in the ingest chain, which has no caller today; D3b (2555) gives it one.
6. **Legacy ids are left as they are.**
   - Rows written before D1 keep `pdf_<md5>`. There is no backfill to new ids: nothing has written the index since the operator CLI was deleted (2564).
   - The rule for a legacy id is the original 2465 rule: its chunks are deleted only when no other row holds that base id. The delete service and `scripts/erase_user.py` check this with `NOT EXISTS`. It is pinned with two owners on one legacy id (`test_document_delete_2816.py`).
   - The column is unique today, so the check removes nothing now. It is there for an index restored from a backup.
7. **Delete order** (2816):
   1. flush the documents row and its upload or saved-output row;
   2. delete the chunks;
   3. delete the bytes;
   4. the caller commits.

   The links are `ondelete RESTRICT`, not CASCADE: a cascade could drop the only row holding a base id and orphan its chunks. So the handle is never committed as gone while chunks remain. If a database step fails, nothing outside the database has been touched.

## Consequences

- **"This person's documents" is one query** over `documents` by `owner_id`, whatever the source. Each existing reader kept its old population (indexed rows) until its owner decides otherwise.
- **Duplicates are allowed and visible.** If the product ever wants to say "you already uploaded this", it reads `content_sha256`. It must not merge rows on it.
- **D3 inherits two id schemes.** New ingests use `doc_<id>`, and legacy rows keep `pdf_<md5>`. Any search or delete over chunks has to handle both until the legacy chunks are gone. When D3a builds the new collection, the legacy collection's lifetime is decided there.
- **The ingest chain has a deadline.** If D3b isn't in a sprint by the end of sprint 6 (Thursday 2027-01-21), the chain comes back to Arch as a delete proposal (2815).

## Not decided here

- Federated documents (`connector`, `external_item_id`, `external_version`) are named in the table but unwritten until D4. Their identity rule comes with D4.
- What happens to the legacy `pm_knowledge` collection is D3a's decision.
