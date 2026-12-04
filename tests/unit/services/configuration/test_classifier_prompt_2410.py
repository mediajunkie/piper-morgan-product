"""Issue 2410 (Arch's rulings of 2026-12-01: mails 01M8SMQND7, 01M8SPBEEE, 01M8SPZ8Y9):
the intent classifier's system prompt is one frozen text for everyone except xian's
own principal and a call with no principal.

Before: the classifier's prompt was formatted at run time from whatever fed the reply
(the person's stored row, the neutral default, PIPER.md or the loader's fallback), so
an edit meant for replies could move routing. The 2026-11-20 screen showed any change
to that prompt moves routing.

The 2026-12-01 screen (``dev/2026/12/01/2410-classifier-screen/``) set the split:
- replacing the fallback text with base B's text: GO (arm F);
- replacing PIPER.md with it: NO-GO, one write landed on another object (arm A). So
  xian's principal and no-principal calls keep PIPER.md as the classifier's base.

Also here (01M8SPZ8Y9): when another principal's row cannot be read, their REPLY is
built on the neutral default, not on PIPER.md, which is xian's context.

Layer: ``PersonalizationService.resolve_system_prompt`` and the loader, with the
repository and the PM lookup replaced and the real texts. Not a database, not a model.
"""

import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest

from services.configuration import personalization_service as ps_module
from services.configuration.personalization_repository import PersonalizationContextRepository
from services.configuration.personalization_service import (
    NEUTRAL_DEFAULT_CONTEXT,
    PersonalizationService,
)
from services.configuration.piper_config_loader import (
    CLASSIFIER_SYSTEM_PROMPT,
    MINIMAL_SYSTEM_PROMPT,
    REPLY_BEHAVIOR_GUIDELINES_LINES,
    PiperConfigLoader,
    piper_config_loader,
)

PM = UUID("11111111-1111-1111-1111-111111112410")
TESTER = "22222222-2222-2222-2222-222222222410"

#: The text every tester's classifier ran on before this change (base B, 2026-11-20).
BASE_B_SHA256 = "7756b59481ff241b94f21fcf49c0b7b25aafc6d707f6710494a4e56c02f9c003"
#: A heading only PIPER.md's formatted prompt carries.
PIPER_MD_ONLY = "## SYSTEM IDENTITY"

SEEDED = SimpleNamespace(context=dict(NEUTRAL_DEFAULT_CONTEXT), is_seeded_default=True)
EDITED = SimpleNamespace(
    context={"User Context": "this person's own words about their work"},
    is_seeded_default=False,
)
RAISES = RuntimeError("the database did not answer")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _neutral_reply() -> str:
    return piper_config_loader._format_system_prompt(
        dict(NEUTRAL_DEFAULT_CONTEXT), REPLY_BEHAVIOR_GUIDELINES_LINES
    )


async def _resolve(user_id, row, *, for_reply):
    """``row`` is what the row read returns; an exception instance makes it raise."""
    read = AsyncMock(side_effect=row) if isinstance(row, Exception) else AsyncMock(return_value=row)
    with (
        patch.object(ps_module, "_resolve_pm_owner_id_safe", new=AsyncMock(return_value=PM)),
        patch.object(PersonalizationContextRepository, "get_or_seed_default", new=read),
    ):
        out = await PersonalizationService().resolve_system_prompt(
            user_id, MagicMock(), for_reply=for_reply
        )
    return out, read


# ── the constant ────────────────────────────────────────────────────────────────


#: ADR-085 condition 5 (issue 2505): each router-hidden entry is reachable only when the
#: classifier itself names one of its registered keys, and no pin measures that. The
#: measurement is a recorded paid read: first run 2026-12-04, record in
#: ``dev/2026/12/04/2505-classifier-measurement/``. It was taken on THIS prompt and THESE
#: models. A change to the frozen prompt's sha, to the classifier's model on any provider
#: beta serves, or to its settings needs the measurement RE-RUN (Arch sets the bar from a
#: PLANNED line first) BEFORE the pin below is updated. Updating a pin without the re-run
#: lets a hidden entry's served reply fall to the floor with every test green.
CONDITION_5_RECORD = "dev/2026/12/04/2505-classifier-measurement"
CONDITION_5_MEASURED_MODELS = {"anthropic": "claude-sonnet-4-6", "openai": "gpt-4o"}
CONDITION_5_MEASURED_SETTINGS = {"model_tier": "default", "temperature": 0.3, "max_tokens": 500}


def test_the_constant_is_base_bs_bytes():
    # A changed sha: re-run the condition-5 measurement first (see CONDITION_5_RECORD).
    assert _sha(CLASSIFIER_SYSTEM_PROMPT) == BASE_B_SHA256


def test_the_classifiers_model_and_settings_are_the_ones_condition_5_was_measured_on():
    """Issue 2505 (Arch 2026-12-04): a model swap must meet the re-run trigger too.

    A failure here is not fixed by editing the expected values. Re-run the measurement
    on the new model or settings, record it, and only then move this pin with the record's
    path.
    """
    from services.llm.config import MODEL_CONFIGS, PROVIDER_MODELS

    assert MODEL_CONFIGS["intent_classification"] == CONDITION_5_MEASURED_SETTINGS
    tier = MODEL_CONFIGS["intent_classification"]["model_tier"]
    chosen = {name: PROVIDER_MODELS[name][tier].value for name in CONDITION_5_MEASURED_MODELS}
    assert chosen == CONDITION_5_MEASURED_MODELS


def test_the_condition_5_record_is_in_the_repository():
    from pathlib import Path

    record = Path(__file__).resolve().parents[4] / CONDITION_5_RECORD
    for name in (
        "report-anthropic-12-neutral.md",
        "report-anthropic-12-piper_md.md",
        "report-openai.md",
        "phrases-12.txt",
    ):
        assert (record / name).is_file(), name
    assert len(CLASSIFIER_SYSTEM_PROMPT) == 945


def test_it_was_frozen_from_the_neutral_default_and_is_text_now():
    """On the day it was frozen it equalled the formatted neutral default. It is stored
    as text: the module holds no call that builds it."""
    from pathlib import Path

    src = (
        Path(__file__).resolve().parents[4]
        / "services"
        / "configuration"
        / "piper_config_loader.py"
    ).read_text(encoding="utf-8")
    start = src.index("CLASSIFIER_SYSTEM_PROMPT: str = (")
    literal = src[start : src.index("\n)\n", start)]
    assert "format" not in literal and "NEUTRAL_DEFAULT_CONTEXT" not in literal
    assert PIPER_MD_ONLY not in CLASSIFIER_SYSTEM_PROMPT


def test_editing_the_neutral_default_or_the_fallback_reply_leaves_it_unchanged(monkeypatch):
    monkeypatch.setitem(NEUTRAL_DEFAULT_CONTEXT, "User Context", "new words for replies")
    monkeypatch.setattr(
        PiperConfigLoader, "_format_system_prompt", lambda self, config, *a: "A DIFFERENT BASE"
    )
    assert _sha(CLASSIFIER_SYSTEM_PROMPT) == BASE_B_SHA256
    assert PiperConfigLoader()._get_default_system_prompt(for_reply=False) == (
        CLASSIFIER_SYSTEM_PROMPT
    )


# ── who gets it ─────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "row", [SEEDED, EDITED, None, RAISES], ids=["seeded", "edited", "row is None", "read raises"]
)
async def test_every_other_principals_classifier_gets_the_constant(row):
    out, read = await _resolve(TESTER, row, for_reply=False)
    assert out == CLASSIFIER_SYSTEM_PROMPT
    assert PIPER_MD_ONLY not in out
    # No row is read for the classifier, so nothing a person saves can move routing,
    # and there is no failure path.
    read.assert_not_awaited()


@pytest.mark.asyncio
async def test_an_edited_rows_words_never_reach_the_classifier():
    out, _ = await _resolve(TESTER, EDITED, for_reply=False)
    assert "this person's own words" not in out


@pytest.mark.asyncio
@pytest.mark.parametrize("for_reply", [False, True])
@pytest.mark.parametrize("user_id", [str(PM), None, "not-a-uuid"], ids=["xian", "none", "bad id"])
async def test_xians_principal_and_no_principal_are_unchanged(user_id, for_reply):
    """Byte-identical to main on both sides: PIPER.md, one text for both calls. An
    edit to PIPER.md still moves xian's routing and needs its own arm-A screen."""
    out, read = await _resolve(user_id, SEEDED, for_reply=for_reply)
    assert out == piper_config_loader.get_system_prompt(for_reply=for_reply)
    assert PIPER_MD_ONLY in out
    assert out != CLASSIFIER_SYSTEM_PROMPT
    read.assert_not_awaited()


@pytest.mark.parametrize("case", ["missing", "unparseable", "format fails"])
def test_with_no_usable_piper_md_the_classifier_gets_the_constant(tmp_path, monkeypatch, case):
    """No built-in stand-in text feeds a classifier: a missing file and a file that
    does not parse (both give the loader's default dict), and a format that raises
    (the loader's fallback prompt; arm F). The reply side keeps its stand-ins."""
    path = tmp_path / "PIPER.md"
    if case == "unparseable":
        path.write_text("no headings here, so nothing parses\n", encoding="utf-8")
    elif case == "format fails":
        path.write_text("## User Context\nsomeone\n", encoding="utf-8")
    loader = PiperConfigLoader(config_path=str(path))
    if case == "format fails":

        def _raise(self, config, *a):
            raise ValueError("cannot format")

        monkeypatch.setattr(PiperConfigLoader, "_format_system_prompt", _raise)
    assert loader.get_system_prompt() == CLASSIFIER_SYSTEM_PROMPT
    assert loader.get_system_prompt(for_reply=False) == CLASSIFIER_SYSTEM_PROMPT
    reply = loader.get_system_prompt(for_reply=True)
    assert reply != CLASSIFIER_SYSTEM_PROMPT and reply.startswith("You are Piper Morgan")
    # CXO 2026-12-01 (mail 01M8SRMNMC): no stand-in invents a person's context.
    for invented in ("OneJob", "MCP implementation", "Content Creation", "Daily standup at 6 AM"):
        assert invented not in reply, invented
    if case == "format fails":
        # Nothing can be formatted at all: the one sentence, and it does not raise.
        assert reply == MINIMAL_SYSTEM_PROMPT
    else:
        assert reply == _neutral_reply()


def test_the_stand_in_config_is_the_neutral_default_and_a_copy():
    """One source (CXO): the dict used with no usable PIPER.md is the neutral default.
    ``UserContextService`` reads it too; it finds no projects or priorities in it,
    where the old dict named three projects that were nobody's."""
    loader = PiperConfigLoader()
    config = loader._get_default_config()
    assert config == NEUTRAL_DEFAULT_CONTEXT and config is not NEUTRAL_DEFAULT_CONTEXT
    config["User Context"] = "changed by a caller"
    assert loader._get_default_config() == NEUTRAL_DEFAULT_CONTEXT

    from services.user_context_service import UserContextService

    service = UserContextService()
    assert service._extract_projects(dict(NEUTRAL_DEFAULT_CONTEXT)) == []
    assert service._extract_priorities(dict(NEUTRAL_DEFAULT_CONTEXT)) == []
    assert service._extract_organization(dict(NEUTRAL_DEFAULT_CONTEXT)) is None


# ── the reply on a failed read is the neutral default, not xian's file ──────────


@pytest.mark.asyncio
@pytest.mark.parametrize("row", [None, RAISES], ids=["row is None", "read raises"])
async def test_a_failed_read_builds_the_reply_on_the_neutral_default(row):
    out, read = await _resolve(TESTER, row, for_reply=True)
    assert out == _neutral_reply()
    assert PIPER_MD_ONLY not in out
    read.assert_awaited_once()


@pytest.mark.asyncio
async def test_a_failed_read_is_still_logged(monkeypatch):
    seen = []
    monkeypatch.setattr(
        ps_module, "logger", SimpleNamespace(warning=lambda event, **kw: seen.append(event))
    )
    await _resolve(TESTER, RAISES, for_reply=True)
    assert seen == ["personalization_context_resolution_failed"]


@pytest.mark.asyncio
async def test_a_good_read_builds_the_reply_as_before():
    seeded, _ = await _resolve(TESTER, SEEDED, for_reply=True)
    assert seeded == _neutral_reply()
    edited, _ = await _resolve(TESTER, EDITED, for_reply=True)
    assert edited == piper_config_loader._format_system_prompt(
        dict(EDITED.context), REPLY_BEHAVIOR_GUIDELINES_LINES
    )
    assert "this person's own words" in edited


def test_the_neutral_default_lives_in_a_leaf_module_both_import():
    """Arch's placement (mail 01M8SRXDX6): one object, imported by the loader and the
    personalization service from a module that imports nothing of ours, so the config
    loader never pulls in the database layer to get it."""
    import ast
    from pathlib import Path

    from services.configuration import neutral_context
    from services.configuration import personalization_service as service_module

    assert service_module.NEUTRAL_DEFAULT_CONTEXT is neutral_context.NEUTRAL_DEFAULT_CONTEXT
    root = Path(__file__).resolve().parents[4] / "services" / "configuration"

    def imported(name):
        tree = ast.parse((root / name).read_text(encoding="utf-8"))
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module)
            elif isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
        return found

    assert imported("neutral_context.py") == {"typing"}
    loader_imports = imported("piper_config_loader.py")
    assert "services.configuration.neutral_context" in loader_imports
    for layer in ("personalization_service", "personalization_repository", "database"):
        assert not any(layer in module for module in loader_imports), layer
