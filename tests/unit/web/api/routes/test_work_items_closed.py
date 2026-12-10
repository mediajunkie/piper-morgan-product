"""The work-items routes are closed (2026-12-09, HOST's ruling; Arch concurs).

The ``work_items`` table has no owner column. The list returned every account's rows to
any signed-in account, and the create wrote rows nobody owned. Until an owner column
exists (a migration) both routes refuse for everyone, before any repository is opened,
whatever the body or the session. Nothing is deleted. The page stays at its address
but is not linked, and it no longer offers to add an item.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from web.api.routes import work_items

ROOT = Path(__file__).resolve().parents[5]
SESSION = SimpleNamespace(sub="22222222-2222-4222-8222-222222222222")


def _no_repository():
    return patch(
        "services.database.repositories.WorkItemRepository.__init__",
        side_effect=AssertionError("a work-items route opened the repository"),
    )


async def test_the_list_is_empty_and_reads_nothing():
    with _no_repository():
        assert await work_items.list_work_items(current_user=SESSION) == {
            "work_items": [],
            "count": 0,
        }


async def test_the_create_is_404_and_writes_nothing():
    with _no_repository(), pytest.raises(HTTPException) as refused:
        await work_items.create_work_item(current_user=SESSION)
    assert refused.value.status_code == 404


def test_neither_route_takes_a_body_or_a_repository():
    """FastAPI resolves dependencies and validates a body before the handler runs, so a
    repository dependency would open a session, and a body would answer 422 instead of
    the refusal. Neither route may take either."""
    for handler in (work_items.list_work_items, work_items.create_work_item):
        params = inspect.signature(handler).parameters
        assert list(params) == ["current_user"], (handler.__name__, list(params))
    source = inspect.getsource(work_items)
    assert "WorkItemRepository" not in source
    assert "get_work_item_repository" not in source


def test_the_routes_are_still_mounted_where_they_were():
    paths = {(route.path, tuple(sorted(route.methods))) for route in work_items.router.routes}
    assert paths == {("/api/v1/work-items", ("GET",)), ("/api/v1/work-items", ("POST",))}


def test_the_rail_does_not_link_the_page():
    rail = (ROOT / "templates/components/nav_rail.html").read_text(encoding="utf-8")
    assert 'href="/work-items"' not in rail
    assert 'id="nav-work-items"' not in rail


def test_the_page_offers_no_way_to_add_an_item():
    page = (ROOT / "templates/work_items.html").read_text(encoding="utf-8")
    assert "createWorkItem" not in page
    assert "Add work item" not in page
    assert "method: 'POST'" not in page and 'method: "POST"' not in page
