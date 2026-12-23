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

The 2621 script counts by default and writes only with `--write` (HOST's conditions). The count
needs no key and prints, for each column, the rows with content and the rows not yet ciphertext:
names and numbers only. With `--write` it first checks the key decrypts a value the app already
wrote, then reads every row back before its batch commits. Arch's condition for 2621: the count
before and after; after must read 0 on all five columns. That number is what takes "Standups
aren't encrypted yet" off /terms, /privacy and the Feature Guide.

Order: the deploy that carries the new types first, then the count, the backfill (`--write`, which
prints its own before and after), and the count again on its own.
HOST reads the before and after counts; the numbers go on the issue.

## Rollback after a backfill is forward-only

HOST's note, Arch's 2577 condition (12-11). Before `--write` runs, rolling back to the previous image
is safe: plain rows still read. **After `--write`, the previous image cannot read the converted
rows** (it finds a ciphertext string where it expects text, a list or an object), so recovery is a
roll forward, not a redeploy of the previous image. Each backfill's promotion note names the
previous image's sha and says this; 2577's rollback plan names every backfill that changed what
old code can read.

A row the app re-saves while the backfill runs is left as the app wrote it: the UPDATE carries the
plaintext filter, so a row that is already ciphertext matches nothing and counts as skipped.

## Names-only counts on beta

`scripts/beta_counts_names_only.py` (HOST's ask, 12-11) prints the counts HOST's custody record needs, as one command xian runs instead of hand-typed SQL: `repositories.deactivated`, `work_items.rows`, `work_items.naming_a_project`, `secure_credentials.uuid_not_a_current_user` and `secure_credentials.no_uuid_in_name` (until 12-11 one line, `without_an_account_id`), and the masked names of those rows (`secure_credentials.name`: every UUID reads `<uuid>`, only known provider and generic words print, a run of digits reads `<number>` and anything else `<other>`, so a username never prints; the label only, never the value). It also prints `uploaded_files.encrypted`, `.plain` and `.missing_on_disk`: for each stored path it reads only the first seven bytes, looking for the `PMENC1:` marker. And it prints `chroma.pm_knowledge`, the collection's `.count()`, which reads no document, or "absent". That one is the only count that isn't a plain `SELECT`: it opens the app's Chroma store (a second process on the same volume) and only when the store's `chroma.sqlite3` already exists, so it never creates one. It prints no value (it reads stored paths to open the files, and never prints them), writes nothing, and on an error prints the error's class only. Each count stands alone, so one error doesn't hide the rest.

Since 12-23 it also prints the export counts issue 2159's step 2 waits on (Exec's ask, so xian runs one line and not twenty):
- `<table>.rows` and `<table>.<column>.set` for the JSON columns the export leaves out until a count is read: a number only.
- `<table>.<column>.kind_and_length` for the five encrypted JSON columns: the JSON kind (one of six fixed words) and the length's bucket (0, 1-9, 10-99, 100-999, 1000+), with the number of rows. The bucketing is done in the query, so no exact length is read.
- `<table>.<column>.at_the_length_of_an_encrypted_empty_value` for the same five: how many rows hold a stored string of the one length an encrypted empty list or object has. The length comes from the encryption scheme in code and is never printed. The count is "empty or equally short": a JSON value of one or two characters is stored at the same length.
- `<table>.<column>.key` for five columns of objects: the key names and the number of rows holding each. A key name prints only if code names it (the export's own list of kept keys for that column, or the preference manager's key constants for the inner keys under `users.preferences.upm`). Any other key name is counted on one `<other>` line and never printed. No value is selected.

It also prints the 2580 group D count: `conversation_turns.intent_action.<action>.last_30_days` for fifteen fixed action names, a number each. The names are a list in the script, compared with the turn's stored intent label; nothing a person typed is selected.

Every transaction on the script's connection is read-only (HOST, 12-23): the server refuses a write, whatever the query text.
