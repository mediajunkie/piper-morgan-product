"""Issue 2703: project integrations: config allow-list.

A project integration's settings hold only the keys named for its type
(``PROJECT_INTEGRATION_CONFIG_KEYS``). A write with any other key is refused, and a read leaves
any other key out, whatever a row stored earlier holds. The refusal quotes nothing that was sent.
"""

import logging
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.domain import models as domain
from services.shared_types import IntegrationType

ROOT = Path(__file__).resolve().parents[5]
LINE = "That integration's settings aren't valid. Check them and try again."
NOT_ALLOWED = "value-that-must-never-come-back"

# One key outside the list for each type, with the keys the type needs so the refusal is the
# allow-list's and not the missing-key check's.
OUTSIDE = [
    ("github", {"repository": "owner/repo", "token": NOT_ALLOWED}),
    ("jira", {"url": "https://example.invalid", "project_key": "P", "api_token": NOT_ALLOWED}),
    ("linear", {"team_id": "team", "api_key": NOT_ALLOWED}),
    ("slack", {"channel": "#updates", "webhook_url": NOT_ALLOWED}),
]
INSIDE = [
    ("github", {"repository": "owner/repo"}),
    ("jira", {"url": "https://example.invalid", "project_key": "P"}),
    ("linear", {"team_id": "team"}),
    ("slack", {"channel": "#updates"}),
]


class Claims:
    def __init__(self):
        self.sub = str(uuid4())
        self.user_id = self.sub
        self.user_email = "test@example.com"


def _row(type_value, config, project_id):
    row = MagicMock()
    row.id = str(uuid4())
    row.project_id = project_id
    row.type = IntegrationType(type_value)
    row.name = "An integration"
    row.config = dict(config)
    row.is_active = True
    row.created_at = None
    row.to_domain.return_value = row
    return row


@pytest.fixture
def harness():
    from services.auth.auth_middleware import get_current_user
    from web.api.dependencies import get_project_integration_repository, get_project_repository
    from web.api.routes.projects import router

    user = Claims()
    project = MagicMock()
    project.id = str(uuid4())
    project.owner_id = user.sub
    project_repo = MagicMock()
    project_repo.get_by_id = AsyncMock(return_value=project)
    repo = MagicMock()
    repo.list_by_project = AsyncMock(return_value=[])
    repo.get_by_project_and_type = AsyncMock(return_value=None)
    repo.get_by_id = AsyncMock(return_value=None)
    repo.create = AsyncMock()
    repo.update = AsyncMock()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_project_repository] = lambda: project_repo
    app.dependency_overrides[get_project_integration_repository] = lambda: repo
    return TestClient(app), project, repo


def test_the_list_names_every_type_and_no_secret_shaped_key():
    assert set(domain.PROJECT_INTEGRATION_CONFIG_KEYS) == set(IntegrationType)
    every_key = set().union(*domain.PROJECT_INTEGRATION_CONFIG_KEYS.values())
    assert every_key == {"repository", "url", "project_key", "team_id", "channel"}


@pytest.mark.parametrize("type_value,config", OUTSIDE)
def test_create_refuses_a_key_outside_the_list_and_stores_nothing(
    harness, caplog, type_value, config
):
    client, project, repo = harness
    with caplog.at_level(logging.DEBUG):
        response = client.post(
            f"/api/v1/projects/{project.id}/integrations",
            json={"type": type_value, "name": "N", "config": config},
        )
    assert response.status_code == 422
    assert response.json()["detail"] == LINE
    assert NOT_ALLOWED not in response.text
    assert NOT_ALLOWED not in caplog.text
    repo.create.assert_not_called()


@pytest.mark.parametrize("type_value,config", INSIDE)
def test_create_accepts_the_listed_keys(harness, type_value, config):
    client, project, repo = harness
    created = MagicMock()
    created.id = str(uuid4())
    created.created_at = None
    repo.create = AsyncMock(return_value=created)
    response = client.post(
        f"/api/v1/projects/{project.id}/integrations",
        json={"type": type_value, "name": "N", "config": config},
    )
    assert response.status_code == 201
    assert response.json()["config"] == config
    assert repo.create.await_args.kwargs["config"] == config


def test_create_refuses_settings_that_are_not_an_object_of_listed_keys(harness):
    client, project, repo = harness
    response = client.post(
        f"/api/v1/projects/{project.id}/integrations",
        json={"type": "slack", "name": "N", "config": {"channel": "#c", "": NOT_ALLOWED}},
    )
    assert response.status_code == 422
    repo.create.assert_not_called()


@pytest.mark.parametrize("type_value,config", OUTSIDE)
def test_update_refuses_a_key_outside_the_list_and_stores_nothing(
    harness, caplog, type_value, config
):
    client, project, repo = harness
    stored = _row(type_value, dict(INSIDE)[type_value], project.id)
    repo.get_by_id = AsyncMock(return_value=stored)
    with caplog.at_level(logging.DEBUG):
        response = client.put(
            f"/api/v1/projects/{project.id}/integrations/{stored.id}", json={"config": config}
        )
    assert response.status_code == 422
    assert response.json()["detail"] == LINE
    assert NOT_ALLOWED not in response.text
    assert NOT_ALLOWED not in caplog.text
    repo.update.assert_not_called()


@pytest.mark.parametrize("type_value,config", OUTSIDE)
def test_a_row_stored_earlier_is_listed_without_the_other_key(harness, type_value, config):
    client, project, repo = harness
    repo.list_by_project = AsyncMock(return_value=[_row(type_value, config, project.id)])
    response = client.get(f"/api/v1/projects/{project.id}/integrations")
    assert response.status_code == 200
    assert NOT_ALLOWED not in response.text
    assert response.json()["integrations"][0]["config"] == dict(INSIDE)[type_value]


@pytest.mark.parametrize("type_value,config", OUTSIDE)
def test_a_row_stored_earlier_is_read_without_the_other_key(harness, type_value, config):
    client, project, repo = harness
    stored = _row(type_value, config, project.id)
    repo.get_by_id = AsyncMock(return_value=stored)
    response = client.get(f"/api/v1/projects/{project.id}/integrations/{stored.id}")
    assert response.status_code == 200
    assert NOT_ALLOWED not in response.text
    assert response.json()["config"] == dict(INSIDE)[type_value]


@pytest.mark.parametrize("type_value,config", OUTSIDE)
def test_an_update_that_leaves_settings_alone_answers_without_the_other_key(
    harness, type_value, config
):
    client, project, repo = harness
    stored = _row(type_value, config, project.id)
    repo.get_by_id = AsyncMock(return_value=stored)
    repo.update = AsyncMock(return_value=stored)
    response = client.put(
        f"/api/v1/projects/{project.id}/integrations/{stored.id}", json={"is_active": False}
    )
    assert response.status_code == 200
    assert NOT_ALLOWED not in response.text
    assert response.json()["config"] == dict(INSIDE)[type_value]


def test_the_project_serialiser_leaves_the_other_key_out():
    project = domain.Project(name="P")
    project.integrations = [
        domain.ProjectIntegration(type=IntegrationType(t), name="N", config=c) for t, c in OUTSIDE
    ]
    out = project.to_dict()
    assert NOT_ALLOWED not in repr(out)
    assert [i["config"] for i in out["integrations"]] == [c for _, c in INSIDE]


def test_the_needed_keys_are_all_on_the_list():
    for type_value, config in INSIDE:
        integration = domain.ProjectIntegration(type=IntegrationType(type_value), config=config)
        assert integration.validate_config()
        assert domain.integration_config_is_allowed(integration.type, config)


def test_the_page_asks_for_no_field_outside_the_list():
    import re

    source = (ROOT / "templates/components/project_config_panel.html").read_text()
    start = source.index("const INTEGRATION_TYPES = {")
    block = source[start : source.index("};", start)]
    asked = set(re.findall(r"\{ key: '(\w+)'", block))
    allowed = set().union(*domain.PROJECT_INTEGRATION_CONFIG_KEYS.values())
    assert asked == allowed
    assert "type: 'password'" not in block


# --- values (HOST and Arch, 2026-12-18): a short string and nothing else ---

BAD_VALUES = [
    ("slack", {"channel": {"x": NOT_ALLOWED}}),
    ("slack", {"channel": [NOT_ALLOWED]}),
    ("slack", {"channel": 7}),
    ("slack", {"channel": None}),
    ("github", {"repository": "r" * (domain.PROJECT_INTEGRATION_CONFIG_VALUE_MAX + 1)}),
]
BAD_JIRA_URLS = [
    f"https://user:{NOT_ALLOWED}@example.invalid",
    f"https://{NOT_ALLOWED}@example.invalid",
    f"https://example.invalid/?token={NOT_ALLOWED}",
    f"https://example.invalid/#{NOT_ALLOWED}",
    "https://example.invalid?",
    "ftp://example.invalid",
    "javascript:alert(1)",
    "example.invalid",
    "https://",
    "https://example.invalid:port",
    "https://example.invalid/a b",
]
GOOD_JIRA_URLS = [
    "https://example.invalid",
    "http://example.invalid:8080/jira",
    "https://team.example.invalid/browse/P-1",
]


@pytest.mark.parametrize("type_value,config", BAD_VALUES)
def test_create_refuses_a_value_that_is_not_a_short_string(harness, type_value, config):
    client, project, repo = harness
    response = client.post(
        f"/api/v1/projects/{project.id}/integrations",
        json={"type": type_value, "name": "N", "config": config},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == LINE
    assert NOT_ALLOWED not in response.text
    repo.create.assert_not_called()


def test_a_value_at_the_cap_is_accepted():
    value = "r" * domain.PROJECT_INTEGRATION_CONFIG_VALUE_MAX
    assert domain.integration_config_is_allowed(IntegrationType.GITHUB, {"repository": value})


@pytest.mark.parametrize("url", BAD_JIRA_URLS)
def test_create_and_update_refuse_a_jira_address_that_is_not_plain(harness, url):
    client, project, repo = harness
    config = {"url": url, "project_key": "P"}
    response = client.post(
        f"/api/v1/projects/{project.id}/integrations",
        json={"type": "jira", "name": "N", "config": config},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == LINE
    assert NOT_ALLOWED not in response.text
    repo.create.assert_not_called()

    stored = _row("jira", dict(INSIDE)["jira"], project.id)
    repo.get_by_id = AsyncMock(return_value=stored)
    response = client.put(
        f"/api/v1/projects/{project.id}/integrations/{stored.id}", json={"config": config}
    )
    assert response.status_code == 422
    assert NOT_ALLOWED not in response.text
    repo.update.assert_not_called()


@pytest.mark.parametrize("url", GOOD_JIRA_URLS)
def test_a_plain_jira_address_is_accepted(url):
    assert domain.integration_config_is_allowed(
        IntegrationType.JIRA, {"url": url, "project_key": "P"}
    )


@pytest.mark.parametrize("url", BAD_JIRA_URLS[:4])
def test_a_stored_jira_address_that_is_not_plain_is_never_returned(harness, url):
    client, project, repo = harness
    stored = _row("jira", {"url": url, "project_key": "P"}, project.id)
    repo.list_by_project = AsyncMock(return_value=[stored])
    repo.get_by_id = AsyncMock(return_value=stored)
    listed = client.get(f"/api/v1/projects/{project.id}/integrations")
    single = client.get(f"/api/v1/projects/{project.id}/integrations/{stored.id}")
    for response in (listed, single):
        assert response.status_code == 200
        assert NOT_ALLOWED not in response.text
    assert listed.json()["integrations"][0]["config"] == {"project_key": "P"}
    assert single.json()["config"] == {"project_key": "P"}


def test_a_stored_value_that_is_not_a_short_string_is_never_returned():
    out = domain.allowed_integration_config(IntegrationType.SLACK, {"channel": {"x": NOT_ALLOWED}})
    assert out == {}
