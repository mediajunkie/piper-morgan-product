"""Issue 2894, the third shape: a name written bare inside a sentence reads as typed.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

Web read the restore reply on beta 986ac46252 as "Welcome back, zeta q_r_s!" for a
project named ``*zeta* q_r_s``: no quotation marks, no list marker, so neither census
saw it. The count for this shape keys on the value's name
(``scripts/check_unescaped_quoted_values.py --count-bare-names``); the reply builders
inside it were found by reading and are pinned here by what they write.
"""

from __future__ import annotations

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Project
from services.intent_service.milestone_render import render_one_milestone
from services.intent_service.reminder_copy import markdown_literal, plain_text
from services.intent_service.write_confirm_words import link_repo_confirm_words
from services.onboarding.portfolio_service import PortfolioService

pytestmark = pytest.mark.unit

NAME = "*zeta* q_r_s"
SHOWN = markdown_literal(NAME)


def _project(user_id: str, archived: bool) -> Project:
    return Project(
        id=str(uuid4()),
        owner_id=user_id,
        name=NAME,
        description="scratch",
        is_archived=archived,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )


def _service(*projects) -> PortfolioService:
    repo = MagicMock()
    repo.get_by_id = AsyncMock(side_effect=list(projects))
    repo.update = AsyncMock()
    repo.delete = AsyncMock()
    return PortfolioService(repo)


def test_the_sample_name_is_one_the_escape_changes():
    assert SHOWN != NAME
    assert plain_text(SHOWN) == NAME


@pytest.mark.asyncio
async def test_the_restore_reply_names_the_project_as_typed():
    """The served sample: the stars were lost and the name read in italics."""
    user_id = str(uuid4())
    archived = _project(user_id, archived=True)
    result = await _service(archived, archived).restore_project(archived.id, user_id)
    assert result.message == f"Welcome back, {SHOWN}! I've restored it to your portfolio."
    assert plain_text(result.message) == (
        f"Welcome back, {NAME}! I've restored it to your portfolio."
    )


@pytest.mark.asyncio
async def test_the_archive_replies_name_the_project_as_typed():
    user_id = str(uuid4())
    active = _project(user_id, archived=False)
    done = await _service(active, active).archive_project(active.id, user_id)
    assert done.message == f"I've archived {SHOWN}. You can restore it anytime."
    archived = _project(user_id, archived=True)
    again = await _service(archived).archive_project(archived.id, user_id)
    assert again.message == f"{SHOWN} is already archived."
    not_archived = await _service(active).restore_project(active.id, user_id)
    assert not_archived.message == f"{SHOWN} isn't archived."


def test_the_link_question_and_its_decline_escape_both_names_and_the_summary_stays_raw():
    words = link_repo_confirm_words("o/my_repo_x", NAME)
    assert words.question == f"Link o/my\\_repo\\_x to {SHOWN}? (yes/no)"
    assert words.decline == (
        f"Okay, I won't link o/my\\_repo\\_x to {SHOWN}. Nothing has been changed."
    )
    assert words.summary == f"link o/my_repo_x to {NAME}"


def test_a_milestone_title_in_bold_reads_as_typed():
    line = render_one_milestone({"title": "v2 *final* a_b", "open_issues": 0, "closed_issues": 0})
    assert line.startswith("**v2 \\*final\\* a\\_b**")
    assert "v2 *final* a_b" in plain_text(line)


def test_plain_names_are_written_as_before():
    words = link_repo_confirm_words("o/repo", "Home")
    assert words.question == "Link o/repo to Home? (yes/no)"
    assert words.decline == "Okay, I won't link o/repo to Home. Nothing has been changed."
