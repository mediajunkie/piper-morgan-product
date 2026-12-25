"""#2064: erase_user.py round trip on a REAL, migrated, SCRATCH Postgres.

Seeds two synthetic users with one row in EVERY planned table (a generic
seeder over ``Base.metadata``, so a new planned table gets seeded without
editing this file), plus an upload file on disk for each. Then:

- count mode reports exactly one row per planned table for user A (two for
  conversation_turns, one per user parent chain) and writes nothing;
- ``--erase`` leaves every count at 0, removes A's upload file and upload dir;
- user B's counts and file are byte-for-byte unchanged.

DESTRUCTIVE against the database it runs on, so it runs ONLY when
``ERASE_USER_2064_DB`` names a scratch database (never ``piper_morgan``):

    createdb piper_2064 && POSTGRES_DB=piper_2064 alembic upgrade head
    ERASE_USER_2064_DB=piper_2064 pytest tests/integration/test_erase_user_roundtrip_2064.py
"""

from __future__ import annotations

import datetime as dt
import importlib
import os
import uuid

import pytest
import sqlalchemy as sa

mod = importlib.import_module("scripts.erase_user")

# Either test database (scripts/ensure-test-db.sh) is a scratch database by
# construction, so a suite pointed at one runs this file without the extra variable.
# Before 2026-12-04 no suite ran it, and its seeding had rotted unseen.
_SUITE_DATABASES = ("piper_morgan_suite1", "piper_morgan_suite2")
_DB = os.getenv("ERASE_USER_2064_DB", "") or (
    os.getenv("POSTGRES_DB", "") if os.getenv("POSTGRES_DB") in _SUITE_DATABASES else ""
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _DB or _DB == "piper_morgan",
        reason="needs ERASE_USER_2064_DB naming a scratch database (never piper_morgan)",
    ),
]


def _engine():
    user = os.getenv("POSTGRES_USER", "piper")
    pw = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5433")
    return sa.create_engine(f"postgresql+psycopg2://{user}:{pw}@{host}:{port}/{_DB}")


def _value_for(col, uid: str, slack_id: str):
    """A synthetic value a NOT NULL column accepts, by name first, then type."""
    name = col.name
    if mod.is_owner_column(name) and name != "slack_user_id":
        return uid
    if name == "slack_user_id":
        return slack_id
    t = col.type
    py = None
    try:
        py = t.python_type
    except (NotImplementedError, AttributeError):
        pass
    if isinstance(t, sa.Enum):
        return t.enums[0]
    if isinstance(t, sa.Boolean) or py is bool:
        return False
    if isinstance(t, (sa.Integer, sa.Numeric, sa.Float)) or py in (int, float):
        return 1
    if isinstance(t, (sa.DateTime, sa.Date)) or py in (dt.datetime, dt.date):
        return dt.datetime.now(dt.timezone.utc)
    if isinstance(t, sa.JSON) or py in (dict, list):
        return {}
    if isinstance(t, sa.ARRAY):
        return []
    if py is uuid.UUID or "UUID" in type(t).__name__.upper():
        return str(uuid.uuid4())
    if isinstance(t, sa.LargeBinary):
        return b"x"
    length = getattr(t, "length", None) or 32
    return f"s{uuid.uuid4().hex}"[:length]


# Postgres CHECK constraints the model doesn't carry: valid values by column.
_OVERRIDES = {
    ("conversations", "lifecycle_state"): "active",
    ("todo_items", "lifecycle_state"): "emergent",
    ("todo_items", "status"): "pending",
    ("todo_items", "priority"): "medium",
    ("projects", "lifecycle_state"): "emergent",
    ("artifacts", "lifecycle_state"): "emergent",
    ("items", "item_type"): "todo",
    ("lists", "item_type"): "todo",
    ("user_grants", "state"): "granted",
    ("people", "source"): "waitlist",
    ("people", "status"): "invited",
    # Issue 2813: the seeded record is its owner's upload's (ck_documents_kind_links).
    ("documents", "source_kind"): "uploaded",
}


def _seed_user(conn, tag: str, upload_base) -> dict:
    """One user and one row in every planned table, FK-consistent."""
    md = mod_metadata()
    uid = str(uuid.uuid4())
    slack_id = f"U{uuid.uuid4().hex[:10].upper()}"
    seeded: dict = {}
    planned = set(mod.plan_tables())
    for table in md.sorted_tables:
        if table.name not in planned:
            continue
        if table.name == "owner_setup_marker":
            # Issue 2474's table holds ONE row (CHECK id = 1) and the erase keeps it,
            # unlinked. So only the first seeded user gets it, by insert or by relinking
            # the row an earlier test's erase left behind. (Found 2026-12-04: this file
            # is skipped without a scratch database, and the seed had failed on this
            # table since the table was added.)
            if tag != "a":
                continue
            if conn.execute(sa.select(table.c.id)).first() is None:
                conn.execute(table.insert().values(id=1, first_user_id=uid))
            else:
                conn.execute(table.update().values(first_user_id=uid))
            seeded[table.name] = {"id": 1, "first_user_id": uid}
            continue
        row = {}
        for col in table.columns:
            fk = next(iter(col.foreign_keys), None)
            if fk is not None:
                target = fk.column.table.name
                if target == "users":
                    row[col.name] = uid
                elif target == table.name:
                    row[col.name] = None  # self-parent: leave the root a root
                elif target in seeded:
                    row[col.name] = seeded[target][fk.column.name]
                elif col.nullable:
                    row[col.name] = None
                continue
            if (table.name, col.name) in _OVERRIDES:
                row[col.name] = _OVERRIDES[(table.name, col.name)]
            elif table.name == "users" and col.name == "id":
                row[col.name] = uid
            elif table.name == "users" and col.name in ("username", "email"):
                row[col.name] = f"erase2064-{tag}-{uid[:8]}" + (
                    "@example.com" if col.name == "email" else ""
                )
            elif table.name == "secure_credentials" and col.name == "name":
                row[col.name] = f"{uid}_github_api_key"
            elif table.name == "uploaded_files" and col.name == "storage_path":
                user_dir = upload_base / uid
                user_dir.mkdir(parents=True, exist_ok=True)
                f = user_dir / "note.txt"
                f.write_bytes(b"synthetic upload " + tag.encode())
                row[col.name] = str(f)
            elif mod.is_owner_column(col.name) or col.name == "slack_user_id":
                row[col.name] = _value_for(col, uid, slack_id)
            elif col.primary_key and isinstance(col.type, sa.Integer):
                continue  # serial
            elif col.primary_key or not col.nullable:
                if col.server_default is not None and not col.primary_key:
                    continue
                if col.default is not None and not col.primary_key:
                    continue
                row[col.name] = _value_for(col, uid, slack_id)
        if table.name == "todo_items":
            row["id"] = seeded["items"]["id"]
        if table.name == "documents":
            # An upload's record links to the upload alone. The link is RESTRICT, so
            # the round trip also proves the plan deletes records before uploads.
            row["artifact_id"] = None
        if table.name == "conversation_links":
            # chk_conversation_links_no_self_link: link the first turn to a second one.
            turns = md.tables["conversation_turns"]
            second = {
                **seeded["conversation_turns"],
                "id": f"t{uuid.uuid4().hex}",
                "turn_number": 2,
            }
            conn.execute(turns.insert().values(**second))
            row["target_id"] = second["id"]
        result = conn.execute(table.insert().values(**row).returning(*table.primary_key.columns))
        pk = result.mappings().one()
        seeded[table.name] = {**row, **dict(pk)}
    return {"uid": uid, "rows": seeded, "file": upload_base / uid / "note.txt"}


def mod_metadata():
    import services.database.models  # noqa: F401  (registers every model table)
    from services.database.models import Base

    return Base.metadata


def _counts(engine, uid, upload_base):
    with engine.connect() as conn:
        census, _ = mod.take_census(conn, uid, upload_base, None, None)
        conn.rollback()
    return census


@pytest.fixture
def seeded(tmp_path):
    engine = _engine()
    upload_base = tmp_path / "uploads"
    with engine.begin() as conn:
        a = _seed_user(conn, "a", upload_base)
        b = _seed_user(conn, "b", upload_base)
    yield engine, upload_base, a, b
    # Leave the scratch DB as we found it, whatever the test did.
    with engine.begin() as conn:
        for who in (a, b):
            present = mod.existing_tables(conn)
            mod.erase_rows(conn, mod.resolve_scope(conn, who["uid"], present), present)
    engine.dispose()


def test_count_then_erase_round_trip(seeded):
    engine, upload_base, a, b = seeded
    b_before = _counts(engine, b["uid"], upload_base)

    lines: list = []
    before = mod.run(
        a["uid"],
        erase=False,
        confirm=None,
        engine=engine,
        upload_base=upload_base,
        out=lines.append,
    )
    # Every planned table is present in the migrated schema and holds A's row.
    assert all(n is not None for n in before.rows.values()), before.rows
    zero = sorted(t for t, n in before.rows.items() if n == 0)
    assert not zero, f"seeded but counted 0 (the plan's predicate misses the seed): {zero}"
    assert before.files["db_known_on_disk"] == 1
    assert before.unplanned_live == []
    assert "github" in before.connectors
    # Count mode wrote nothing.
    assert _counts(engine, a["uid"], upload_base).rows == before.rows
    assert a["file"].exists()
    # Nothing the user typed or their email reached the output.
    text_out = "\n".join(lines)
    assert "@example.com" not in text_out and "erase2064-a" not in text_out

    revoked: list = []

    async def fake_disconnect(uid, connector):
        revoked.append((uid, connector))

    after = mod.run(
        a["uid"],
        erase=True,
        confirm=a["uid"],
        engine=engine,
        upload_base=upload_base,
        disconnect=fake_disconnect,
        out=lines.append,
    )
    assert after.total_rows() == 0, {t: n for t, n in after.rows.items() if n}
    assert all(n == 0 for n in after.rows.values())
    assert not a["file"].exists()
    assert not (upload_base / a["uid"]).exists()
    assert (a["uid"], "github") in revoked

    # B is untouched: same counts, file still there.
    assert _counts(engine, b["uid"], upload_base).rows == b_before.rows
    assert b["file"].exists()

    # Idempotent: a rerun by id after the account is gone finds nothing and erases nothing.
    again = mod.run(
        a["uid"],
        erase=True,
        confirm=a["uid"],
        engine=engine,
        upload_base=upload_base,
        disconnect=fake_disconnect,
        out=lines.append,
    )
    assert again.total_rows() == 0


def test_erase_removes_the_account_s_people_rows_linked_or_not_2573(seeded):
    """Issue 2573 (Arch): the people link is only set when the page is read, so the erase
    must not depend on it. A linked row (seeded generically) and an UNLINKED row whose
    address is the account's email are both gone; a row for another address stays."""
    engine, upload_base, a, b = seeded
    people = mod_metadata().tables["people"]
    email_a = a["rows"]["users"]["email"]
    other = f"p2573_other_{uuid.uuid4().hex[:8]}@example.invalid"
    with engine.begin() as conn:
        for address in (email_a.upper(), other):
            conn.execute(
                people.insert().values(
                    id=uuid.uuid4(), address=address, source="waitlist", status="waitlisted"
                )
            )
    try:
        with engine.connect() as conn:
            n = conn.execute(
                sa.text("SELECT count(*) FROM people WHERE user_id IS NULL AND address = :a"),
                {"a": email_a.upper()},
            ).scalar()
            conn.rollback()
        assert n == 1
        mod.run(
            a["uid"],
            erase=True,
            confirm=a["uid"],
            engine=engine,
            upload_base=upload_base,
            disconnect=lambda uid, connector: _noop(),
            out=lambda line: None,
        )
        with engine.connect() as conn:
            gone = conn.execute(
                sa.text(
                    "SELECT count(*) FROM people WHERE user_id = CAST(:u AS uuid) "
                    "OR lower(address) = :a"
                ),
                {"u": a["uid"], "a": email_a.lower()},
            ).scalar()
            kept = conn.execute(
                sa.text("SELECT count(*) FROM people WHERE address = :o"), {"o": other}
            ).scalar()
            b_kept = conn.execute(
                sa.text("SELECT count(*) FROM people WHERE user_id = CAST(:u AS uuid)"),
                {"u": b["uid"]},
            ).scalar()
            conn.rollback()
        assert gone == 0
        assert kept == 1
        assert b_kept == 1
    finally:
        with engine.begin() as conn:
            conn.execute(sa.text("DELETE FROM people WHERE address = :o"), {"o": other})


async def _noop():
    return None


def test_cross_user_reference_refuses_before_any_outside_store(seeded):
    """Arch's 10-16 pre-flight condition on a real schema: user B's todo sits in
    user A's project (todo_items.project_id -> projects, no ondelete), so the
    erase transaction would roll back at ``projects``. The pre-flight must refuse
    BEFORE the grants, files or Chroma are touched: A's file stays on disk and
    every one of A's rows still counts."""
    engine, upload_base, a, b = seeded
    todo = mod_metadata().tables["todo_items"]
    with engine.begin() as conn:
        conn.execute(
            todo.update()
            .where(todo.c.id == b["rows"]["todo_items"]["id"])
            .values(project_id=a["rows"]["projects"]["id"])
        )
    try:
        a_before = _counts(engine, a["uid"], upload_base)
        lines: list = []
        mod.run(
            a["uid"],
            erase=False,
            confirm=None,
            engine=engine,
            upload_base=upload_base,
            out=lines.append,
        )
        verdict = [ln for ln in lines if ln.startswith("pre-flight:")]
        assert verdict and verdict[0].startswith(
            "pre-flight: would refuse at projects (IntegrityError/ForeignKeyViolation"
        ), verdict

        revoked: list = []

        async def fake_disconnect(uid, connector):
            revoked.append((uid, connector))

        class Chroma:
            calls: list = []

            def get(self, include):
                self.calls.append("get")
                return {"ids": []}

            def delete(self, ids):
                self.calls.append("delete")

        chroma = Chroma()
        with pytest.raises(SystemExit) as exc:
            mod.run(
                a["uid"],
                erase=True,
                confirm=a["uid"],
                engine=engine,
                upload_base=upload_base,
                chroma=chroma,
                disconnect=fake_disconnect,
                out=lines.append,
            )
        msg = str(exc.value.code)
        assert msg.startswith(
            "refusing: pre-flight failed at projects (IntegrityError/ForeignKeyViolation"
        ), msg
        assert "todo_items" in msg and "nothing erased anywhere" in msg
        assert revoked == []  # step 1 never ran
        assert a["file"].exists() and (upload_base / a["uid"]).is_dir()  # step 2 never ran
        assert "delete" not in Chroma.calls  # step 3 never ran
        assert _counts(engine, a["uid"], upload_base).rows == a_before.rows  # step 4 never ran
        assert a_before.total_rows() > 0
    finally:
        # Put B's todo back in B's own project so the fixture teardown can erase both.
        with engine.begin() as conn:
            conn.execute(
                todo.update()
                .where(todo.c.id == b["rows"]["todo_items"]["id"])
                .values(project_id=b["rows"]["projects"]["id"])
            )


def test_erase_removes_a_saved_outputs_record_and_only_its_own_chunks_2813(seeded):
    """Issue 2813 (HOST's erase lines, 2026-12-24). User A also holds a saved output's
    record (linked with RESTRICT, so it must go before the saved output) and an indexed
    row with chunks. User B holds an indexed row too. Erasing A removes A's three
    records, A's saved output and A's chunks, and leaves B's row and B's chunk. A row
    with no base id (the upload's and the saved output's) is never read as a chunk name."""
    engine, upload_base, a, b = seeded
    docs = mod_metadata().tables["documents"]
    base_a, base_b = f"pdf_{uuid.uuid4().hex[:12]}", f"pdf_{uuid.uuid4().hex[:12]}"
    now = dt.datetime.now(dt.timezone.utc)
    with engine.begin() as conn:
        conn.execute(
            docs.insert().values(
                id=str(uuid.uuid4()),
                owner_id=a["uid"],
                source_kind="generated",
                artifact_id=a["rows"]["artifacts"]["id"],
                is_global_pm_domain=False,
                created_at=now,
                updated_at=now,
            )
        )
        for who, base in ((a, base_a), (b, base_b)):
            conn.execute(
                docs.insert().values(
                    id=str(uuid.uuid4()),
                    owner_id=who["uid"],
                    source_kind="operator",
                    chromadb_base_id=base,
                    is_global_pm_domain=False,
                    created_at=now,
                    updated_at=now,
                )
            )

    class Chroma:
        deleted: list = []

        def get(self, include):
            return {"ids": [f"{base_a}_chunk_0", f"{base_a}_chunk_1", f"{base_b}_chunk_0"]}

        def delete(self, ids):
            self.deleted.extend(ids)

    async def fake_disconnect(uid, connector):
        return None

    chroma = Chroma()
    after = mod.run(
        a["uid"],
        erase=True,
        confirm=a["uid"],
        engine=engine,
        upload_base=upload_base,
        chroma=chroma,
        disconnect=fake_disconnect,
        out=lambda _line: None,
    )
    assert after.total_rows() == 0, {t: n for t, n in after.rows.items() if n}
    assert sorted(Chroma.deleted) == [f"{base_a}_chunk_0", f"{base_a}_chunk_1"]
    with engine.connect() as conn:
        mine = conn.execute(
            sa.select(sa.func.count()).select_from(docs).where(docs.c.owner_id == a["uid"])
        ).scalar()
        theirs = conn.execute(
            sa.select(docs.c.chromadb_base_id).where(docs.c.owner_id == b["uid"])
        ).fetchall()
    assert mine == 0
    assert sorted(str(r[0]) for r in theirs) == sorted(["None", base_b])


def test_the_wizards_delete_of_an_unfinished_account_still_succeeds_2813():
    """Issue 2813 (Arch, mail 01MANMMGE31JJJTW31RSD5SHRH). ``scripts/setup_wizard.py``
    removes an unfinished account with one DELETE on ``users``. Such an account has
    never signed in, so it holds no upload or saved output and no record of one, and
    the new RESTRICT links refuse nothing. An account that did hold one would be
    refused loudly rather than leave a record with no owner."""
    from pathlib import Path

    wizard = (Path(__file__).resolve().parents[2] / "scripts/setup_wizard.py").read_text()
    # The statement this test stands for. If the wizard's delete changes, so must this.
    assert "delete(User).where(User.id == existing_user.id)" in wizard

    engine = _engine()
    users = mod_metadata().tables["users"]
    uid = str(uuid.uuid4())
    row = {"id": uid}
    for col in users.columns:
        if col.name == "id":
            continue
        if col.name in ("username", "email"):
            row[col.name] = f"wizard2813-{uid[:8]}" + (
                "@example.com" if col.name == "email" else ""
            )
        elif not col.nullable and col.server_default is None and col.default is None:
            row[col.name] = _value_for(col, uid, "")
    try:
        with engine.begin() as conn:
            conn.execute(users.insert().values(**row))
        with engine.begin() as conn:
            removed = conn.execute(sa.delete(users).where(users.c.id == uid)).rowcount
        assert removed == 1
        with engine.connect() as conn:
            assert conn.execute(sa.select(users.c.id).where(users.c.id == uid)).first() is None
    finally:
        with engine.begin() as conn:
            conn.execute(sa.delete(users).where(users.c.id == uid))
        engine.dispose()
