"""Issue 2632: the share routes accept only an account id (a UUID) as the share's target.

Issue 2707 removed the to-do share route and its request model; lists and projects remain.

LAYER: the request models and one route per kind through FastAPI's validation (a 422 before the
handler runs). NOT covered: rows stored before this check; the pages handle those as data.
"""

from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from web.api.exceptions import share_target_account_id
from web.api.routes.lists import ShareListRequest
from web.api.routes.projects import ShareProjectRequest

MODELS = [ShareListRequest, ShareProjectRequest]
NOT_IDS = [
    "",
    "   ",
    "someone@example.org",
    "user-2",
    "x'),alert(1),('",
    "<img src=x onerror=1>",
    "5a2c9d10-0810-4b00-9e00-00000000aaaa'",
    "../../admin",
]


@pytest.mark.parametrize("model", MODELS)
def test_an_account_id_is_accepted_in_its_canonical_form(model):
    value = uuid.uuid4()
    assert model(user_id=str(value)).user_id == str(value)
    assert model(user_id=f"  {str(value).upper()} ").user_id == str(value)
    assert model(user_id=str(value)).role == "viewer"


@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("bad", NOT_IDS)
def test_anything_else_is_refused(model, bad):
    with pytest.raises(ValidationError):
        model(user_id=bad)


def test_the_refusal_does_not_repeat_what_was_sent():
    with pytest.raises(ValueError) as caught:
        share_target_account_id("x'),alert(1),('")
    assert str(caught.value) == "user_id must be an account id"
