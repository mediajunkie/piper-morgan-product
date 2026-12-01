"""Issue 2481 (Arch's ruling, 2026-12-01, mail 01M8SMQND7): a seeded, never-edited
personalization row follows the CURRENT ``NEUTRAL_DEFAULT_CONTEXT``.

``get_or_seed_default`` copies the constant into a row once. ``resolve_system_prompt``
used to format that stored copy, so two testers who never touched their settings could
be served different prompts depending on when their account was made, and a fix to the
neutral context reached only new accounts.

It moved nothing served when it landed: the constant had not changed since it was
created, so every seeded row's copy equalled it. Since issue 2410 the constant is
reply-only: the classifier's prompt for these accounts is a frozen text of its own.

Layer: ``PersonalizationService.resolve_system_prompt`` with the repository replaced
and the real loader's formatter. Not a database row, not a model call.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from services.configuration.personalization_repository import PersonalizationContextRepository
from services.configuration.personalization_service import (
    NEUTRAL_DEFAULT_CONTEXT,
    PersonalizationService,
)
from services.configuration.piper_config_loader import (
    CLASSIFIER_BEHAVIOR_GUIDELINES_LINES,
    REPLY_BEHAVIOR_GUIDELINES_LINES,
    piper_config_loader,
)

_USER = "22222222-2222-2222-2222-222222222481"
OLD_SEED = {"User Context": "an older seed's words, copied when this row was made"}
OWN_TEXT = {"User Context": "this person's own words, saved from their settings"}


async def _resolve(row, *, for_reply):
    with (
        patch(
            "services.configuration.personalization_service._resolve_pm_owner_id_safe",
            new=AsyncMock(return_value=UUID("11111111-1111-1111-1111-111111111111")),
        ),
        patch.object(
            PersonalizationContextRepository,
            "get_or_seed_default",
            new=AsyncMock(return_value=row),
        ),
    ):
        return await PersonalizationService().resolve_system_prompt(
            _USER, MagicMock(), for_reply=for_reply
        )


def _formatted(context, *, for_reply):
    lines = REPLY_BEHAVIOR_GUIDELINES_LINES if for_reply else CLASSIFIER_BEHAVIOR_GUIDELINES_LINES
    return piper_config_loader._format_system_prompt(dict(context), lines)


@pytest.mark.asyncio
async def test_a_seeded_row_with_an_old_copy_resolves_to_the_current_constant():
    """The reply. (Since issue 2410 landed the classifier's call reads no row at all:
    it gets the frozen ``CLASSIFIER_SYSTEM_PROMPT``; test_classifier_prompt_2410.py.)"""
    row = SimpleNamespace(context=dict(OLD_SEED), is_seeded_default=True)
    out = await _resolve(row, for_reply=True)
    assert out == _formatted(NEUTRAL_DEFAULT_CONTEXT, for_reply=True)
    assert "an older seed's words" not in out
    # The stored copy is not rewritten by a read.
    assert row.context == OLD_SEED


@pytest.mark.asyncio
async def test_an_edited_row_resolves_to_its_own_text():
    row = SimpleNamespace(context=dict(OWN_TEXT), is_seeded_default=False)
    out = await _resolve(row, for_reply=True)
    assert out == _formatted(OWN_TEXT, for_reply=True)
    assert "this person's own words" in out


@pytest.mark.asyncio
async def test_a_seeded_row_whose_copy_equals_the_constant_is_unchanged():
    """Every seeded row today: the same reply text as before this change."""
    row = SimpleNamespace(context=dict(NEUTRAL_DEFAULT_CONTEXT), is_seeded_default=True)
    assert await _resolve(row, for_reply=True) == _formatted(
        NEUTRAL_DEFAULT_CONTEXT, for_reply=True
    )


def test_an_upsert_clears_the_flag():
    """What makes "never edited" detectable: an explicit save sets the flag False
    unless the caller says otherwise, and only the lazy seed says otherwise. The
    repository's own file tests the write on a real table."""
    import inspect

    default = (
        inspect.signature(PersonalizationContextRepository.upsert)
        .parameters["is_seeded_default"]
        .default
    )
    assert default is False
    src = inspect.getsource(PersonalizationContextRepository.upsert)
    assert "row.is_seeded_default = is_seeded_default" in src
    seed_src = inspect.getsource(PersonalizationContextRepository.get_or_seed_default)
    assert "is_seeded_default=True" in seed_src
