"""2619: a repository row goes with its last project link, and the delete route deletes.

Arch's ruling (12-11): the repository row exists only to be linked. Unlinking (web and chat both go
through ``RepositoryRepository.unlink_from_project``) deletes the row when it removes the row's last
link; with another link left, the row stays. ``DELETE /api/v1/repositories/{id}`` deletes the row and
its links (``delete_with_links``) instead of setting ``is_active=False``.

LAYER: real Postgres (the shared ``db_session`` fixture), the real repository class, and the rows
read back with SQL.
"""

from __future__ import annotations

import uuid

from sqlalchemy import text

from services.database.models import ProjectDB, ProjectRepositoryLinkDB, RepositoryDB, User
from services.database.repositories import RepositoryRepository


async def _user(db_session) -> str:
    from services.auth.password_service import PasswordService

    name = f"repo2619_{uuid.uuid4().hex[:10]}"
    u = User(
        id=uuid.uuid4(),
        username=name,
        email=f"{name}@test.invalid",
        password_hash=PasswordService().hash_password("Xx-test-pass-1!"),
        is_active=True,
    )
    db_session.add(u)
    await db_session.flush()
    return str(u.id)


async def _world(db_session, projects: int):
    owner = await _user(db_session)
    project_ids = []
    for i in range(projects):
        pid = f"p2619_{uuid.uuid4().hex[:10]}"
        db_session.add(ProjectDB(id=pid, owner_id=owner, name=f"Project {i} {pid}"))
        project_ids.append(pid)
    rid = f"r2619_{uuid.uuid4().hex[:10]}"
    db_session.add(
        RepositoryDB(id=rid, owner_id=owner, full_name="owner/repo2619", display_name="repo2619")
    )
    await db_session.flush()
    for pid in project_ids:
        db_session.add(
            ProjectRepositoryLinkDB(
                id=str(uuid.uuid4()), project_id=pid, repository_id=rid, linked_by=owner
            )
        )
    await db_session.flush()
    return owner, rid, project_ids


async def _count(db_session, table: str, column: str, value: str) -> int:
    return (
        await db_session.execute(
            text(f"SELECT count(*) FROM {table} WHERE {column} = :v"), {"v": value}
        )
    ).scalar_one()


async def test_unlinking_the_last_link_deletes_the_repository_row(db_session):
    try:
        _, rid, (pid,) = await _world(db_session, projects=1)
        repo = RepositoryRepository(db_session)

        assert await repo.unlink_from_project(rid, pid) is True

        assert await _count(db_session, "project_repository_links", "repository_id", rid) == 0
        assert await _count(db_session, "repositories", "id", rid) == 0
    finally:
        await db_session.rollback()


async def test_unlinking_one_of_two_links_keeps_the_repository_row(db_session):
    try:
        _, rid, (p1, p2) = await _world(db_session, projects=2)
        repo = RepositoryRepository(db_session)

        assert await repo.unlink_from_project(rid, p1) is True

        assert await _count(db_session, "project_repository_links", "repository_id", rid) == 1
        assert await _count(db_session, "repositories", "id", rid) == 1

        assert await repo.unlink_from_project(rid, p2) is True
        assert await _count(db_session, "repositories", "id", rid) == 0
    finally:
        await db_session.rollback()


async def test_delete_with_links_deletes_the_row_and_every_link(db_session):
    """What DELETE /api/v1/repositories/{id} now does (no is_active=False row left behind)."""
    try:
        _, rid, _ = await _world(db_session, projects=2)
        repo = RepositoryRepository(db_session)

        assert await repo.delete_with_links(rid) is True

        assert await _count(db_session, "project_repository_links", "repository_id", rid) == 0
        assert await _count(db_session, "repositories", "id", rid) == 0
        assert await repo.delete_with_links(rid) is False  # nothing left to delete
    finally:
        await db_session.rollback()
