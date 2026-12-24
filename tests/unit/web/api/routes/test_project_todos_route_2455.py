"""#2455: the project page reads the project's open todos.

The page said "No work items for this project" right after chat confirmed a todo
added to that project. Arch's rule (2026-11-27): a new owner-scoped route makes the
ONE call chat's "Open todos in <project>" makes (#2301), returns structured rows,
and a failed read is never an empty list. CXO's words (same day): two lines on the
page, and the Work Items section is hidden there.

Layer: the route through FastAPI's TestClient with the todo service and the project
repository replaced; and the template's source. What the page RENDERS is tested in
jsdom: tests/frontend/unit/project-page-todos-2455.test.js.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

TEMPLATE = Path("templates/project_detail.html")


@dataclass
class _Claims:
    sub: str


class _Page(list):
    capped = False


def _todo(text, priority="medium", due=None):
    return SimpleNamespace(
        id=str(uuid4()),
        text=text,
        priority=priority,
        completed=False,
        status="pending",
        due_date=due,
    )


def _client(user_id, project, todos=None, list_raises=None):
    from services.auth.auth_middleware import get_current_user
    from web.api.dependencies import get_project_repository
    from web.api.routes.projects import router

    repo = MagicMock()
    repo.get_by_id = AsyncMock(return_value=project)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: _Claims(sub=user_id)
    app.dependency_overrides[get_project_repository] = lambda: repo

    service = MagicMock()
    if list_raises is not None:
        service.list_todos = AsyncMock(side_effect=list_raises)
    else:
        service.list_todos = AsyncMock(return_value=todos if todos is not None else _Page())
    return TestClient(app, raise_server_exceptions=False), repo, service


def _project(name="Launch"):
    return SimpleNamespace(id=str(uuid4()), name=name)


SERVICE = "services.todo.todo_management_service.TodoManagementService"


def test_one_open_todo_comes_back_as_one_structured_row():
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, _Page([_todo("send the invites")]))
    with patch(SERVICE, return_value=service):
        response = client.get(f"/api/v1/projects/{project.id}/todos")
    assert response.status_code == 200
    assert response.json() == {
        # Issue 2794: every row carries ``due``; None for an undated row.
        "todos": [{"text": "send the invites", "due": None, "repeat": 1, "priority": None}],
        "count": 1,
        "cap_line": None,
        "project_id": project.id,
    }


def test_it_makes_the_one_call_chat_makes_and_no_other():
    """Arch: ``list_todos(user_id, include_completed=False, project_id)``, once."""
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project)
    with patch(SERVICE, return_value=service):
        client.get(f"/api/v1/projects/{project.id}/todos")
    service.list_todos.assert_awaited_once_with(
        user_id=UUID(user_id), include_completed=False, project_id=project.id
    )
    assert [c[0] for c in service.method_calls] == ["list_todos"]


def test_ownership_is_checked_the_way_the_work_items_route_checks_it():
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project)
    with patch(SERVICE, return_value=service):
        client.get(f"/api/v1/projects/{project.id}/todos")
    repo.get_by_id.assert_awaited_once_with(project.id, owner_id=user_id)


def test_someone_elses_project_is_a_404_and_no_todo_read_is_made():
    user_id = str(uuid4())
    client, repo, service = _client(user_id, None)
    with patch(SERVICE, return_value=service):
        response = client.get(f"/api/v1/projects/{uuid4()}/todos")
    assert response.status_code == 404
    service.list_todos.assert_not_awaited()


def test_a_failed_read_is_a_500_never_an_empty_list():
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, list_raises=RuntimeError("db down"))
    with patch(SERVICE, return_value=service):
        response = client.get(f"/api/v1/projects/{project.id}/todos")
    assert response.status_code == 500
    assert "todos" not in response.json()


def test_a_read_that_found_none_is_a_200_with_an_empty_list():
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, _Page())
    with patch(SERVICE, return_value=service):
        response = client.get(f"/api/v1/projects/{project.id}/todos")
    assert response.status_code == 200
    assert response.json()["todos"] == []
    assert response.json()["count"] == 0


def test_rows_keep_chats_order_grouping_and_priority_note():
    """The same lines ``format_todo_list_grouped`` numbers: a repeat is one row; only
    urgent and high carry a note (chat shows no note for medium or low)."""
    from services.consciousness.todo_consciousness import format_todo_list_grouped

    todos = _Page(
        [
            _todo("call the caterer", "urgent"),
            _todo("review prs", "high"),
            _todo("review prs", "high"),
            _todo("book the venue", "medium"),
            _todo("tidy the doc", "low"),
        ]
    )
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, todos)
    with patch(SERVICE, return_value=service):
        rows = client.get(f"/api/v1/projects/{project.id}/todos").json()["todos"]
    assert rows == [
        {"text": "call the caterer", "due": None, "repeat": 1, "priority": "urgent"},
        {"text": "review prs", "due": None, "repeat": 2, "priority": "high"},
        {"text": "book the venue", "due": None, "repeat": 1, "priority": None},
        {"text": "tidy the doc", "due": None, "repeat": 1, "priority": None},
    ]
    # The page's rows, written the way the page writes them, are chat's numbered lines.
    chat_lines = format_todo_list_grouped(todos, header="h").split("\n")[1:]
    page_lines = [
        f"{n}. {r['text']}"
        + (f" (×{r['repeat']})" if r["repeat"] > 1 else "")
        + (f" ({r['priority']})" if r["priority"] else "")
        for n, r in enumerate(rows, 1)
    ]
    assert page_lines == chat_lines


def _page_lines(rows):
    """The page's rows, written the way ``renderProjectTodos`` writes them."""
    return [
        r["text"]
        + (f" ({r['due']})" if r["due"] else "")
        + (f" (×{r['repeat']})" if r["repeat"] > 1 else "")
        + (f" ({r['priority']})" if r["priority"] else "")
        for r in rows
    ]


def test_2794_dated_rows_say_their_date_in_the_persons_day_and_match_chat():
    """Arch (01MAMTQ8XW): the page groups as chat groups, by title and due date, so it
    shows the date; no two rendered rows are equal; the row count equals the groups.
    CXO (01MAMTR5S9): the list's own words. The person's day is Dec 24 in Los
    Angeles: a value at 03:00 UTC on the 25th is due today there."""
    from datetime import date, datetime, timezone
    from zoneinfo import ZoneInfo

    from services.consciousness import todo_consciousness as tc
    from services.intent_service import context_assembler

    la = ZoneInfo("America/Los_Angeles")
    utc = timezone.utc
    todos = _Page(
        [
            _todo("call mom", due=datetime(2026, 12, 21, tzinfo=utc)),
            _todo("call mom", due=datetime(2026, 12, 26, tzinfo=utc)),
            _todo("call mom", due=datetime(2026, 12, 26, tzinfo=utc)),
            _todo("call mom", "urgent", due=datetime(2026, 12, 25, 3, 0, tzinfo=utc)),
            _todo("call mom"),
        ]
    )
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, todos)
    seen = []

    async def _resolve(uid):
        seen.append(str(uid))
        return date(2026, 12, 24), la

    with (
        patch(SERVICE, return_value=service),
        patch.object(context_assembler, "_resolve_user_today", _resolve),
    ):
        rows = client.get(f"/api/v1/projects/{project.id}/todos").json()["todos"]
    assert rows == [
        {"text": "call mom", "due": "overdue, was due Mon, Dec 21", "repeat": 1, "priority": None},
        {"text": "call mom", "due": "due Sat, Dec 26", "repeat": 2, "priority": None},
        {"text": "call mom", "due": "due today", "repeat": 1, "priority": "urgent"},
        {"text": "call mom", "due": None, "repeat": 1, "priority": None},
    ]
    assert seen == [user_id]  # the person's zone, read once
    page = _page_lines(rows)
    assert len(set(page)) == len(page) == 4  # no two rendered rows are equal
    # ...and they are chat's numbered lines for the same rows and the same day.
    chat = tc.format_todo_list_grouped(
        todos, header="h", user_today=date(2026, 12, 24), user_zone=la
    ).split("\n")[1:]
    assert [f"{n}. {line}" for n, line in enumerate(page, 1)] == chat
    assert not tc.turn_day_is_set()  # the read put the day back


def test_2794_a_failed_zone_read_still_returns_dated_rows_that_differ():
    """No day known: each dated row still says its date (with the year), so rows that
    differ only by date never read the same."""
    from datetime import datetime, timezone

    from services.intent_service import context_assembler

    async def _boom(uid):
        raise RuntimeError("no zone")

    utc = timezone.utc
    todos = _Page(
        [
            _todo("call mom", due=datetime(2026, 12, 21, tzinfo=utc)),
            _todo("call mom", due=datetime(2026, 12, 26, tzinfo=utc)),
        ]
    )
    user_id, project = str(uuid4()), _project()
    client, repo, service = _client(user_id, project, todos)
    with (
        patch(SERVICE, return_value=service),
        patch.object(context_assembler, "_resolve_user_today", _boom),
    ):
        response = client.get(f"/api/v1/projects/{project.id}/todos")
    assert response.status_code == 200
    assert [r["due"] for r in response.json()["todos"]] == [
        "due Mon, Dec 21, 2026",
        "due Sat, Dec 26, 2026",
    ]


def test_a_capped_list_carries_chats_own_cap_line():
    from services.intent_service.project_status_todos import CAP_LINE

    todos = _Page([_todo("a"), _todo("b")])
    todos.capped = True
    user_id, project = str(uuid4()), _project("Launch")
    client, repo, service = _client(user_id, project, todos)
    with patch(SERVICE, return_value=service):
        data = client.get(f"/api/v1/projects/{project.id}/todos").json()
    assert data["cap_line"] == CAP_LINE.format(count=2, project="Launch")


# --- the template's source -------------------------------------------------


def _served_source() -> str:
    """The template without its Jinja comments: what can reach a browser."""
    return re.sub(r"\{#.*?#\}", "", TEMPLATE.read_text(), flags=re.S)


def test_the_page_carries_cxos_two_lines_word_for_word():
    served = _served_source()
    assert "'No open to-dos in this project.'" in served
    assert (
        "\"I couldn't check this project's to-dos just now. Reload the page to try again.\""
        in served
    )
    assert "<h2>Open to-dos</h2>" in served


def test_the_page_reads_the_todos_route_and_not_the_work_items_route():
    served = _served_source()
    assert "/api/v1/projects/${projectId}/todos" in served
    assert "/work-items" not in served


@pytest.mark.parametrize(
    "gone",
    [
        "Work Items",
        "No work items for this project",
        "Work items linked to this project will appear here.",
        'id="work-item-count"',
        'id="work-items-container"',
        "loadWorkItems",
        "renderWorkItems",
    ],
)
def test_the_work_items_section_is_not_served_on_the_project_page(gone):
    """CXO: hide it, don't rename it; its line promised something no person can do."""
    assert gone not in _served_source()
