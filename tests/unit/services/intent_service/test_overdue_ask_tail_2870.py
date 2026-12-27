"""Issue 2870: "mark the overdue one as done" is the overdue ask, on a fresh complete only.

Concept: served on beta 8d3977a82b, ``mark the overdue one as done`` on an account
holding a to-do titled "file the overdue report" asked ``Mark "file the overdue
report" as done?``. Two things missed issue 2864's change A: the tail "as done" on
the whole message, and the router's name "overdue one" with the article dropped.
Arch's ruling (mail 01MAWAGGXGXSAFN5NX2K5BD8H1, option 2): the fresh ask alone reads
the message once more with one closing completion tail removed (a closed tuple of
literal endings, not a pattern) and the router's one name once more with "the" in
front when it starts with "overdue" and holds no article. The pick's own test
(``reminder_clear._asks_for_overdue``) still decides and is not changed, so no armed
pick's answer moves.

Layer: whole turns through the real ``IntentService.process_intent`` with the
classifier's result fixed and the to-do service a list in memory (the fixtures of
``test_numbered_delete_always_asks_2675`` and ``test_overdue_reference_2864``); the
floor's ask is called directly. No router model, not a served chat.
"""

import pytest

from services.intent_service.floor_write_ask import complete_todo_write_ask
from services.intent_service.overdue_reference import (
    COMPLETION_TAILS,
    NONE_OVERDUE_LINE,
    asks_for_overdue_row,
    several_overdue_opening,
    with_leading_article,
    without_completion_tail,
)
from services.intent_service.reminder_clear import _asks_for_overdue
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)
from tests.unit.services.intent_service.test_overdue_reference_2864 import (
    OVERDUE,
    REST,
    _floor_request,
    _rows,
)

SERVED = "mark the overdue one as done"
REPORT = "file the overdue report"
#: The two ways the served turn can arrive: no router target, and the router's name
#: with the article dropped.
MISSES = [None, ["name:overdue one"]]


def _with_the_report():
    return _rows() + [_todo(REPORT)]


async def _complete(monkeypatch, service, message, targets, session):
    _classified(monkeypatch, service, message, router_targets=targets, action="complete_todo")
    return await service.process_intent(message=message, session_id=session, user_id=_USER)


# ── the two readings, as functions ──


def test_the_tails_are_a_closed_tuple_of_literal_endings():
    assert COMPLETION_TAILS == ("as completed", "as complete", "as finished", "as done", "done")


@pytest.mark.parametrize(
    "message,left",
    [
        ("mark the overdue one as done", "mark the overdue one"),
        ("Mark the overdue one as DONE.", "mark the overdue one"),
        ("mark the overdue one as complete", "mark the overdue one"),
        ("mark the overdue one as completed!", "mark the overdue one"),
        ("mark the overdue one as finished", "mark the overdue one"),
        ("mark the overdue one done", "mark the overdue one"),
        ("mark the overdue one  as done ", "mark the overdue one"),
        ("mark the overdue one", None),  # no tail
        ("mark the overdue one undone", None),  # "undone" is not the word "done"
        ("done", None),  # a tail is an ending after other words
        ("", None),
        (None, None),
    ],
)
def test_one_closing_tail_is_removed(message, left):
    assert without_completion_tail(message) == left


def test_only_one_tail_is_removed():
    assert without_completion_tail("mark it as done done") == "mark it as done"


@pytest.mark.parametrize(
    "name,result",
    [
        ("overdue one", "the overdue one"),
        ("Overdue One", "the overdue one"),
        ("overdue report", "the overdue report"),
        ("the overdue one", None),  # it has its article
        ("an overdue one", None),
        ("overdue the one", None),  # another article anywhere
        ("report overdue", None),  # does not start with "overdue"
        ("", None),
        (None, None),
    ],
)
def test_the_article_goes_in_front_of_a_name_that_starts_with_overdue(name, result):
    assert with_leading_article(name) == result


@pytest.mark.parametrize(
    "message",
    [SERVED, "Mark the overdue one as done.", "mark the overdue one as complete"]
    + ["complete the overdue to-do as finished", "mark the one that's overdue done"],
)
def test_the_overdue_ask_with_a_tail_is_the_ask(message):
    assert asks_for_overdue_row(message)


@pytest.mark.parametrize(
    "message",
    ["mark file the overdue report as done", "mark the overdue report as done"]
    + ["complete the overdue report", "mark the one that isn't overdue as done"]
    + ["mark the overdue one undone", "the overdue one is done"],
)
def test_a_message_that_only_mentions_overdue_is_still_not_the_ask(message):
    assert not asks_for_overdue_row(message)


def test_the_routers_name_without_its_article_is_the_ask():
    said = "could you mark the overdue one off for me"
    assert not asks_for_overdue_row(said)
    assert asks_for_overdue_row(said, ["overdue one"])
    assert not asks_for_overdue_row(said, ["overdue report"])
    assert not asks_for_overdue_row(said, ["overdue one", "call mom"])


def test_the_picks_own_test_is_not_widened():
    """Option 2: the pattern every armed pick reads is as it was."""
    assert not _asks_for_overdue(SERVED)
    assert not _asks_for_overdue("overdue one")
    assert _asks_for_overdue("mark the overdue one")


# ── whole turns: both misses now get the overdue reply ──


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_several_overdue_asks_about_the_overdue_rows_not_the_title(
    monkeypatch, service, todos, targets
):
    todos["todos"] = _with_the_report()
    out = await _complete(monkeypatch, service, SERVED, targets, _session())
    assert out.message.startswith(several_overdue_opening(3))
    assert all(title in out.message for title in OVERDUE)
    assert not any(title in out.message for title in REST)
    assert REPORT not in out.message
    assert "Which one should I complete?" in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_a_number_then_completes_that_overdue_row_only(monkeypatch, service, todos, targets):
    todos["todos"] = _with_the_report()
    session = _session()
    await _complete(monkeypatch, service, SERVED, targets, session)
    out = await service.process_intent(message="2", session_id=session, user_id=_USER)
    assert todos["completed"] == ["sweep the porch"], out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_one_overdue_gets_the_confirm_about_it_and_a_yes_completes_only_it(
    monkeypatch, service, todos, targets
):
    todos["todos"] = _rows(overdue=["call mom"]) + [_todo(REPORT)]
    session = _session()
    out = await _complete(monkeypatch, service, SERVED, targets, session)
    assert out.message.endswith('Mark "call mom" as done? (yes/no)')
    assert todos["completed"] == []
    await service.process_intent(message="yes", session_id=session, user_id=_USER)
    assert todos["completed"] == ["call mom"]


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_none_overdue_says_so_and_does_not_fall_to_the_title(
    monkeypatch, service, todos, targets
):
    todos["todos"] = _rows(overdue=[]) + [_todo(REPORT)]
    out = await _complete(monkeypatch, service, SERVED, targets, _session())
    assert NONE_OVERDUE_LINE in out.message
    assert REPORT not in out.message
    assert todos["completed"] == []


LONGER = "could you mark the overdue one off for me"


@pytest.mark.asyncio
async def test_the_bare_router_name_alone_gets_the_overdue_reply(monkeypatch, service, todos):
    """The message is not the ask and carries no tail: only the router's name
    "overdue one", read with its article, makes this the overdue ask."""
    todos["todos"] = _with_the_report()
    assert not asks_for_overdue_row(LONGER)
    out = await _complete(monkeypatch, service, LONGER, ["name:overdue one"], _session())
    assert out.message.startswith(several_overdue_opening(3))
    assert REPORT not in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_the_floors_ask_reads_the_bare_router_name_alone(service, todos):
    todos["todos"] = _with_the_report()
    _intent, request = _floor_request(service, LONGER, _session(), ["name:overdue one"])
    ask = await complete_todo_write_ask(request)
    assert ask.armed is True and ask.reply.startswith(several_overdue_opening(3))
    assert REPORT not in ask.reply
    assert todos["completed"] == []


# ── a title that mentions overdue is still a name ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets",
    [
        ("complete the overdue report", None),
        ("complete the overdue report", ["name:the overdue report"]),
        ("mark file the overdue report as done", None),
        ("mark file the overdue report as done", [f"name:{REPORT}"]),
        ("mark the overdue report as done", ["name:overdue report"]),
    ],
)
async def test_a_title_that_mentions_overdue_is_still_matched_as_a_name(
    monkeypatch, service, todos, message, targets
):
    todos["todos"] = _with_the_report()
    out = await _complete(monkeypatch, service, message, targets, _session())
    assert REPORT in out.message or todos["completed"] == [REPORT]
    assert NONE_OVERDUE_LINE not in out.message
    assert several_overdue_opening(3) not in out.message


# ── the floor's ask, the third road ──


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_the_floors_ask_reads_the_tail_and_the_bare_name(service, todos, targets):
    todos["todos"] = _with_the_report()
    _intent, request = _floor_request(service, SERVED, _session(), targets)
    ask = await complete_todo_write_ask(request)
    assert ask.words is None and ask.armed is True
    assert ask.reply.startswith(several_overdue_opening(3))
    assert REPORT not in ask.reply
    assert todos["completed"] == []


# ── an armed pick's answer is unchanged (option 2 does not reach picks) ──


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", MISSES)
async def test_said_to_an_armed_delete_pick_it_is_still_not_an_answer(
    monkeypatch, service, todos, targets
):
    """Measured on main before this change: the delete pick takes the turn itself
    (the classifier is not asked), does not read it as the overdue ask, and asks
    again over the whole list. Nothing is deleted or completed."""
    todos["todos"] = _with_the_report()
    session = _session()
    _classified(monkeypatch, service, "delete 9", router_targets=["9"], action="delete_todo")
    first = await service.process_intent(message="delete 9", session_id=session, user_id=_USER)
    assert "Which one should I delete?" in first.message

    asked = []
    _classified(monkeypatch, service, SERVED, router_targets=targets, action="complete_todo")
    fixed = service.intent_classifier.classify_multiple

    async def _counted(msg, context=None, user_id=None, session_id=None):
        asked.append(msg)
        return await fixed(msg, context=context, user_id=user_id, session_id=session_id)

    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _counted)
    out = await service.process_intent(message=SERVED, session_id=session, user_id=_USER)
    assert asked == []
    assert out.message.startswith("Still not sure which to-do you mean")
    assert several_overdue_opening(3) not in out.message
    assert REPORT in out.message and all(title in out.message for title in OVERDUE + REST)
    assert todos["completed"] == [] and todos["deleted"] == []
