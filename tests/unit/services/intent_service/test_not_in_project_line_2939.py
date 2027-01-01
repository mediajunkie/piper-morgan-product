"""Issue 2939: a to-do saved in no project, whose title holds a stored project's name,
says so.

Measured 2026-12-31: "add a to-do to Launch to order the banner" comes back from the
router with no project and "Launch to order the banner" as its title, 6 of 6. The reply
was only "I've added 'Launch to order the banner' to your to-dos." CXO's interim line
(her file project-name-as-task-word-2939-words-and-bar-cxo-2026-12-31.md) adds:
"It isn't in a project. If you meant the Launch project, say "to the Launch project"."

The gate is Arch's: a stored project name standing in the saved title as whole words,
any case. Code reads no meaning and makes no model call; nothing is armed and nothing
is stored differently. The lever itself (a model call at the create) is a later change.

LAYER: the gate's functions; whole create turns through the rail entry with the store
and the project read replaced (the 2297 fixtures). No model call, no database.
NOT COVERED: what the router returns for a sentence. Each turn is handed the arguments
recorded for it on 2026-12-31.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from services.intent_service import todo_project_attach as attach
from tests.unit.services.intent_service.test_todo_project_attach_2297 import (  # noqa: F401
    USER,
    _intent,
    _project,
    _run,
    _service,
    projects,
)

LINE = ' It isn\'t in a project. If you meant the Launch project, say "to the Launch project".'
TWO = [_project("p1", "Launch"), _project("p2", "One Job")]


# --- the gate ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Launch to order the banner", "Launch"),
        ("launch the site", "Launch"),  # any case; the model is not asked here
        ("order the banner for LAUNCH.", "Launch"),
        ("tell one job about it", "One Job"),
        ("call the printer", None),
        ("relaunch the launcher", None),  # whole words only
        ("one more job", None),  # the name's words must stand together
        ("", None),
    ],
)
def test_a_stored_name_is_found_only_as_whole_words(title, expected):
    assert attach.stored_name_in_title(TWO, title) == expected


def test_the_first_name_in_the_title_is_the_one_named():
    assert attach.stored_name_in_title(TWO, "one job before launch") == "One Job"
    assert attach.stored_name_in_title(TWO, "launch before one job") == "Launch"


def test_of_two_names_starting_at_the_same_word_the_longer_is_named():
    stored = [_project("p1", "Launch"), _project("p3", "Launch Prep")]
    assert attach.stored_name_in_title(stored, "ask about launch prep") == "Launch Prep"
    assert attach.stored_name_in_title(stored, "ask about launch") == "Launch"


def test_a_project_with_no_name_or_no_projects_finds_nothing():
    assert attach.stored_name_in_title([], "launch the site") is None
    assert attach.stored_name_in_title([_project("p9", "  ")], "launch the site") is None


# --- the words (CXO's) -------------------------------------------------------------------


def test_the_line_is_cxos_sentence_with_the_stored_name():
    assert attach.not_in_project_line(TWO, "launch to order the banner") == LINE


def test_a_name_that_ends_in_project_says_project_once():
    stored = [_project("p4", "Site project")]
    assert attach.not_in_project_line(stored, "tidy the site project notes") == (
        ' It isn\'t in a project. If you meant the Site project, say "to the Site project".'
    )


def test_no_stored_name_in_the_title_is_no_line():
    assert attach.not_in_project_line(TWO, "call the printer") == ""


# --- whole create turns --------------------------------------------------------------------


async def test_the_recorded_miss_says_it_is_not_in_a_project(projects):
    """The arguments the router returned for Web's sentence on 2026-12-31, 6 of 6."""
    projects[USER] = list(TWO)
    svc = _service()
    result = await _run(
        _intent(
            "add a to-do to Launch to order the banner", {"text": "Launch to order the banner"}
        ),
        svc,
    )
    assert result.message == "I've added 'Launch to order the banner' to your to-dos." + LINE
    assert result.message.count("It isn't in a project.") == 1
    # CXO's bar row (c): the stored to-do is what it was without the line.
    assert [c["text"] for c in svc.todo_handlers._calls] == ["Launch to order the banner"]
    assert "project_id" not in svc.todo_handlers._calls[0]


async def test_a_task_that_only_holds_the_word_gets_the_line_too(projects):
    """CXO accepts this: the to-do is saved as typed, and the line only says how to put
    it in the project if that was meant."""
    projects[USER] = list(TWO)
    svc = _service()
    result = await _run(_intent("add a to-do to launch the site", {"task": "launch the site"}), svc)
    assert result.message == "I've added 'launch the site' to your to-dos." + LINE
    assert [c["text"] for c in svc.todo_handlers._calls] == ["launch the site"]


async def test_an_attached_to_do_never_gets_the_line(projects):
    projects[USER] = list(TWO)
    svc = _service()
    result = await _run(
        _intent(
            "add a to-do to One Job to call the printer",
            {"text": "call the printer", "project": "One Job"},
        ),
        svc,
    )
    assert result.message == "I've added 'call the printer' to One Job."
    assert svc.todo_handlers._calls[0]["project_id"] == "p2"


@pytest.mark.parametrize("stored", [[], [_project("p2", "One Job")]])
async def test_a_title_with_no_stored_name_gets_todays_reply(projects, stored):
    projects[USER] = list(stored)
    svc = _service()
    result = await _run(
        _intent("add a to-do to Launch to order the banner", {"text": "order the banner"}), svc
    )
    assert result.message == "I've added 'order the banner' to your to-dos."


@pytest.mark.parametrize("failure", [SQLAlchemyError("down"), OSError("down")])
async def test_a_failed_project_read_leaves_todays_reply_and_the_saved_to_do(monkeypatch, failure):
    monkeypatch.setattr(attach, "_active_projects", AsyncMock(side_effect=failure))
    svc = _service()
    result = await _run(
        _intent(
            "add a to-do to Launch to order the banner", {"text": "Launch to order the banner"}
        ),
        svc,
    )
    assert result.message == "I've added 'Launch to order the banner' to your to-dos."
    assert [c["text"] for c in svc.todo_handlers._calls] == ["Launch to order the banner"]


async def test_the_project_read_comes_after_the_write(monkeypatch):
    """2297's promise, restated for this change: the write of a plain create is not
    touched by the project feature. The read happens only once the row is saved."""
    order = []
    svc = _service()
    real_create = svc.todo_handlers.todo_service.create_todo

    async def create(**kwargs):
        order.append("write")
        return await real_create(**kwargs)

    async def read(user_id):
        order.append("read")
        return list(TWO)

    svc.todo_handlers.todo_service.create_todo = create
    monkeypatch.setattr(attach, "_active_projects", read)
    await _run(_intent("add todo: buy oat milk", {"text": "buy oat milk"}), svc)
    assert order == ["write", "read"]
    assert svc.todo_handlers._calls == [
        {
            "user_id": svc.todo_handlers._calls[0]["user_id"],
            "text": "buy oat milk",
            "priority": "medium",
        }
    ]


async def test_the_line_follows_a_dated_reply(projects, monkeypatch):
    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value="America/Los_Angeles"))
    projects[USER] = list(TWO)
    svc = _service()
    result = await _run(
        _intent(
            "add a to-do to Launch to order the banner tomorrow",
            {"text": "Launch to order the banner", "due": "tomorrow"},
        ),
        svc,
    )
    assert result.message.startswith("I've added 'Launch to order the banner' to your to-dos, due ")
    assert result.message.endswith("." + LINE)


# --- the note's own read (Arch's conditions) ------------------------------------------------


async def test_a_read_slower_than_the_ceiling_leaves_todays_reply(monkeypatch):
    import asyncio

    async def slow(user_id):
        await asyncio.sleep(5)
        return list(TWO)

    monkeypatch.setattr(attach, "_active_projects", slow)
    monkeypatch.setattr(attach, "NOTE_READ_CEILING_S", 0.01)
    assert await attach.not_in_project_note(USER, "Launch to order the banner") == ""


async def test_an_empty_title_reads_nothing(monkeypatch):
    monkeypatch.setattr(attach, "_active_projects", AsyncMock(side_effect=AssertionError))
    assert await attach.not_in_project_note(USER, "  ") == ""


async def test_the_failed_read_is_logged_with_its_class_and_no_name(monkeypatch):
    seen = []
    monkeypatch.setattr(attach, "_active_projects", AsyncMock(side_effect=OSError("db: Launch")))
    monkeypatch.setattr(
        attach.logger, "warning", lambda event, **kw: seen.append((event, kw)), raising=False
    )
    assert await attach.not_in_project_note(USER, "Launch to order the banner") == ""
    assert seen == [("not_in_project_note_read_failed", {"error_class": "OSError"})]


async def test_with_the_real_project_read_in_place_the_note_reads_no_database():
    """The suite's own fixture (tests/conftest.py): nothing here replaced the project
    read, so the note sees no projects and no database is opened."""
    assert await attach.not_in_project_note(USER, "Launch to order the banner") == ""


async def test_the_consent_question_reads_no_projects_and_carries_no_line(monkeypatch):
    """Scope: the question a create may be confirmed with is not this line's place."""
    from services.intent_service.write_confirm_words import WriteAskRequest, create_todo_write_ask

    monkeypatch.setattr(attach, "_active_projects", AsyncMock(side_effect=AssertionError))
    intent = _intent("add a to-do to launch the site", {"text": "launch the site"})
    ask = await create_todo_write_ask(
        WriteAskRequest(
            intent=intent,
            message=intent.original_message,
            intent_service=_service(),
            principal=USER,
        )
    )
    assert ask.words.question == 'Add "launch the site" to your to-dos? (yes/no)'


async def test_a_create_of_several_titles_gets_no_line(projects):
    projects[USER] = list(TWO)
    svc = _service()
    result = await _run(
        _intent(
            "add to-dos: launch the site, call the printer",
            {"items": ["launch the site", "call the printer"]},
        ),
        svc,
    )
    assert "It isn't in a project." not in result.message
    assert len(svc.todo_handlers._calls) == 2
