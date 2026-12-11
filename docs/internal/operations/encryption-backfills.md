# Encryption backfills

When a column becomes an encrypted type (`EncryptedString` or `EncryptedJSON` in
`services/security/encrypted_types.py`), new writes are encrypted at once. Rows written earlier stay
plaintext until a backfill converts them. A plaintext row still reads back (the types pass an
unmarked value through), so the change is safe to deploy before the backfill runs.

| Script | Issue | Columns |
|---|---|---|
| `scripts/backfill_encrypt_content_358b.py` | 358-B | conversation turns' message and response, artifacts' content, conversations' preview |
| `scripts/backfill_encrypt_json_1305.py` | 1305 | conversations' context and topics; conversation turns' entities, references, context used and metadata; learned patterns' data (leaf-split) |
| `scripts/backfill_encrypt_standup_2621.py` | 2621 | standup conversations: `current_standup`, `turns`, `context`, `standup_versions`, `partial_capture` |

## Rules every backfill keeps

- It refuses to run without `ENCRYPTION_MASTER_KEY`, so it never writes the marker over plaintext.
- It is idempotent and resumable. An encrypted row stops matching the plaintext filter, so batches
  advance without OFFSET and a re-run converts nothing.
- No DDL. The encrypted types keep the column's type (Text, or JSONB holding a JSON string).
- Its context labels mirror the ones in `services/database/models.py` exactly. A wrong label writes
  ciphertext the app cannot read.

## Running one on beta (xian's hand)

The 2621 script also has a names-only count, `--count`, which needs no key and changes nothing. It
prints, for each column, how many rows are not ciphertext. Arch's condition for 2621: run the count
before and after the backfill; after must read 0 on all five columns. That number is what takes
"Standups aren't encrypted yet" off /terms, /privacy and the Feature Guide.

Order: the deploy that carries the new types first, then the count, the backfill, the count again.
HOST reads the before and after counts; the numbers go on the issue.
