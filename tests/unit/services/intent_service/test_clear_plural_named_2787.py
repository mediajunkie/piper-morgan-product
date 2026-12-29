"""Issue 2787: a clear ask that names a title with a plural noun offered the whole list.

Served on beta 71f3b29ec1 (Web's read, 2026-12-22): ``clear the water the fern todos``
answered ``That would cover 33 to-dos:`` and listed every open to-do, with four
``water the fern`` rows among them. Nothing was written (Web stopped). On this road
the first answer to that question was then applied at once, so ``mark them done`` would
have completed all 33. (Issue 2790 put a yes/no before that write; the pin below with
two rows follows it.)

Cause: the older clear flow (``reminder_clear.maybe_handle_clear_family``) takes every
open row and narrows only when it finds a name; its name pattern read a singular noun
only, so a plural ask named nothing.

Arch's ruling (mail 01MAGBR68BRP5FP15M84881P31, on the issue):

1. a plural noun reads the name, as the singular does;
2. a plural named ask binds every row whose title EQUALS the name, never one that only
   contains it;
3. fail closed: the whole set is offered only when the words between the verb and the
   noun are one of a closed set. Anything else with no named target is asked "which?"
   (issue 2768's words), never offered everything.

Layer: whole turns through the real ``IntentService.process_intent`` and the real clear
flow. Replaced: the to-do store (in memory, records writes), what 'clear' is remembered
to mean, and the classifier's model (a fixed emission). No model call; not a served chat.
"""

import pytest

from services.intent_service import reminder_clear as rc
from services.intent_service.clear_todos import NO_TARGETS_OPENING
from services.intent_service.reminder_clear import detect_clear_family_ask
from tests.unit.services.intent_service import test_overdue_copy_clear_2735 as h

LATER = h._LATER
_ASK = (
    " — when you say 'clear' on a to-do, do you want me to mark it done, or delete it? "
    'I\'ll remember for next time. Say "forget my clear preference" to undo that.'
)
VERB_QUESTION_TAIL = f"Before I touch these{_ASK}"
WHICH = "Which one do you mean? Say the number or the name, or 'never mind' to leave them alone."


def _bound_ids(service, state):
    """The rows the open verb question would act on."""
    return set(h._armed(service, state)["pending_action"]["clear_target_ids"])


def _store(monkeypatch, titles, meaning=None):
    """The 2735 store with these titles in place of its own."""
    state = h._store(monkeypatch, (LATER,) * 4, meaning)
    state["todos"] = [h._todo(t, LATER) for t in titles]
    return state


FERN = ["call mom"] * 2 + ["water the fern"] * 4 + ["review prs", "order the banner"]
VET = ["call the vet"] * 2 + ["call the vet clinic"] * 2 + ["review prs"]


def _wrote_nothing(state):
    return state["completed"] == [] and state["deleted"] == []


# ── The detector: Arch's table ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "message, named, plural",
    [
        ("clear the water the fern todo", "water the fern", False),
        ("clear the water the fern todos", "water the fern", True),
        ("clear the water the fern to-dos", "water the fern", True),
        ("clear the call mom reminders", "call mom", True),
        ("clear the call mom reminder", "call mom", False),
        ('clear the "water the fern" todos', "water the fern", True),
    ],
)
def test_a_plural_noun_reads_the_name_as_the_singular_does(message, named, plural):
    ask = detect_clear_family_ask(message)
    assert ask is not None
    assert (ask.named_target, ask.named_plural) == (named, plural)
    assert ask.bulk_shape is False


@pytest.mark.parametrize(
    "message",
    [
        "clear my todos",
        "clear todos",
        "clear all todos",
        "clear all my to-dos",
        "clear all the reminders",
        "clear all of my to-dos",
        "clear the reminders",
        "clear every todo",
        "please clear all my todos now",
        "handle my reminders",
        "take care of the reminders",
        "reset my todos",
        # Added at review (Arch, CXO): as plain as "all of my".
        "clear all of the reminders",
        "clear out my todos",
        "clear up my to-dos",
    ],
)
def test_the_closed_set_of_bulk_shapes_names_nothing_and_is_bulk(message):
    ask = detect_clear_family_ask(message)
    assert ask is not None
    assert ask.named_target is None and ask.bulk_shape is True


@pytest.mark.parametrize(
    "message",
    [
        "clear call mom todos",
        "clear these todos",
        "clear that reminder",
        "clear some of my todos",
        "clear out all my todos",
        "my todos, clear them",
    ],
)
def test_any_other_wording_with_no_name_is_not_bulk(message):
    """Refuses by default. ``these`` points at something shown (Arch, CXO): the pick
    with the list is the answer. Widening the set is a ruling, not a pattern added
    here."""
    ask = detect_clear_family_ask(message)
    assert ask is not None
    assert ask.named_target is None and ask.bulk_shape is False


def test_the_bulk_set_is_closed_and_is_the_ruled_one():
    assert rc._BULK_BETWEEN_WORDS == frozenset(
        {
            "",
            "my",
            "all",
            "all my",
            "all the",
            "all of my",
            "the",
            "every",
            "all of the",
            "out my",
            "up my",
        }
    )


@pytest.mark.parametrize("message", ["clear the first two reminders", "clear the last three todos"])
def test_positions_in_a_plural_ask_stay_with_the_position_reader(message):
    ask = detect_clear_family_ask(message)
    assert ask is not None and ask.named_target is None and ask.named_plural is False


# ── Whole turns ──────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "clear the water the fern todos",
        "clear the water the fern to-dos",
        'clear the "water the fern" todos',
    ],
)
async def test_the_served_ask_covers_the_four_named_rows_and_no_other(monkeypatch, message):
    """Web's turn. Before: ``That would cover 8 to-dos:`` (the whole store here)."""
    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, message)
    assert out.message == f'Before I touch "water the fern" (×4){_ASK}'
    for other in ("call mom", "review prs", "order the banner"):
        assert other not in out.message
    fern_ids = {t.id for t in state["todos"] if t.text == "water the fern"}
    assert _bound_ids(service, state) == fern_ids
    assert _wrote_nothing(state)


@pytest.mark.asyncio
async def test_reversal_with_the_singular_only_pattern_the_ask_is_the_whole_store(monkeypatch):
    """The fault, and the reason ruling 3 exists: put the old pattern back and the ask
    names nothing. With ruling 3 in place it is asked "which?", not offered everything.
    Take ruling 3 away too and it is the served reply."""
    import re

    monkeypatch.setattr(
        rc,
        "_THE_X_TARGET_RE",
        re.compile(r"\bthe\s+(.{2,60}?)\s+(?:reminder|to-?do)\b", re.IGNORECASE),
    )
    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, "clear the water the fern todos")
    assert out.message.startswith(NO_TARGETS_OPENING)
    assert "That would cover" not in out.message

    monkeypatch.setattr(rc, "_is_bulk_shape", lambda text, pattern: True)
    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, "clear the water the fern todos")
    assert out.message.startswith("That would cover 8 to-dos:")
    assert _wrote_nothing(state)


@pytest.mark.asyncio
async def test_a_plural_name_takes_equal_titles_never_a_longer_one(monkeypatch):
    """The prefix pair (the 2785 lesson): ``call the vet`` never takes
    ``call the vet clinic``."""
    state = _store(monkeypatch, VET)
    service = h._service()
    out = await h._turn(service, state, "clear the call the vet todos")
    assert out.message == f'Before I touch "call the vet" (×2){_ASK}'
    assert "clinic" not in out.message
    vet_ids = {t.id for t in state["todos"] if t.text == "call the vet"}
    assert _bound_ids(service, state) == vet_ids
    assert _wrote_nothing(state)


@pytest.mark.asyncio
async def test_mark_them_done_completes_the_named_rows_only(monkeypatch):
    """The turn Web did not send. Before, it would have completed the store."""
    state = _store(monkeypatch, VET)
    service = h._service()
    await h._turn(service, state, "clear the call the vet todos")
    asked = await h._turn(service, state, "mark them done")
    # Issue 2790: the first answer over more than one row asks complete's own yes/no
    # and writes nothing. (Before 2790 it was applied at once, with no yes/no.)
    assert asked.message == 'Complete 2 to-dos: "call the vet" (2 items)? (yes/no)'
    assert _wrote_nothing(state)
    done = await h._turn(service, state, "yes")
    assert "Marked 2 to-dos done:\n\n- call the vet\n- call the vet" in done.message
    vet_ids = {str(t.id) for t in state["todos"] if t.text == "call the vet"}
    assert {str(i) for i in state["completed"]} == vet_ids
    assert len(state["completed"]) == 2
    assert state["deleted"] == []


@pytest.mark.asyncio
async def test_a_plural_name_is_case_and_space_blind_and_matches_the_title_whole(monkeypatch):
    state = _store(monkeypatch, ["Water  the Fern", "water the fern", "water the fern today"])
    service = h._service()
    out = await h._turn(service, state, "clear the WATER the fern todos")
    # Issue 2886: the list writes each title through ``markdown_literal``, which joins
    # runs of whitespace into one space (the page shows them as one anyway). The stored
    # title keeps its two spaces and both rows are still bound, as the next line pins.
    assert out.message.startswith(
        'That would cover 2 to-dos:\n1. "Water the Fern"\n2. "water the fern"'
    )
    assert len(_bound_ids(service, state)) == 2
    assert "today" not in out.message
    assert _wrote_nothing(state)


@pytest.mark.asyncio
async def test_a_plural_name_no_title_equals_asks_which_as_before(monkeypatch):
    """Only longer titles hold the words: nothing is bound, the pick is asked."""
    state = _store(monkeypatch, ["call the vet clinic", "call the vet clinic", "review prs"])
    service = h._service()
    out = await h._turn(service, state, "clear the call the vet todos")
    assert out.message.startswith(
        "I couldn't confidently match 'call the vet' to exactly one todo — you have:"
    )
    assert "That would cover" not in out.message
    assert _wrote_nothing(state)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message", ["clear call mom todos", "clear some of my todos", "clear these todos"]
)
async def test_a_no_name_ask_outside_the_closed_set_is_asked_which(monkeypatch, message):
    """Ruling 3. Before, each of these was the whole store."""
    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, message)
    assert out.message.startswith(NO_TARGETS_OPENING)
    assert "That would cover" not in out.message
    assert out.message.endswith(WHICH)
    assert h._armed(service, state)["pending_action"]["kind"] == "delete_todo_pick_question"
    assert (out.intent_data or {}).get("clear_not_bulk_shape") is True
    assert _wrote_nothing(state)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "clear my todos",
        "clear all the todos",
        "clear all of my to-dos",
        "clear todos",
        "clear all of the todos",
        "clear out my todos",
        "clear up my to-dos",
    ],
)
async def test_a_bulk_ask_still_offers_the_whole_set(monkeypatch, message):
    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, message)
    assert out.message.startswith("That would cover 8 to-dos:")
    assert out.message.endswith(VERB_QUESTION_TAIL)
    assert len(_bound_ids(service, state)) == 8
    assert _wrote_nothing(state)


@pytest.mark.asyncio
async def test_the_singular_named_ask_keeps_its_exactly_one_rule(monkeypatch):
    """Unchanged: one containing row is taken; several are asked about."""
    state = _store(monkeypatch, ["zs temp a", "zs temp b", "row 1"], h.VALUE_DELETE)
    service = h._service()
    out = await h._turn(service, state, "clear the zs temp b todo")
    assert out.message == "You've set 'clear' to mean delete — delete this to-do? (yes/no)"

    state = _store(monkeypatch, FERN)
    service = h._service()
    out = await h._turn(service, state, "clear the water the fern todo")
    assert out.message.startswith(
        "I couldn't confidently match 'water the fern' to exactly one todo — you have:"
    )
    assert _wrote_nothing(state)


def test_one_name_pattern_still_and_no_new_one():
    """The plural was added to the existing pattern. The bulk check holds no pattern of
    its own: it reads the family verb's and the two noun patterns already there."""
    import inspect

    source = inspect.getsource(rc)
    assert source.count("_THE_X_TARGET_RE = re.compile(") == 1
    bulk = inspect.getsource(rc._is_bulk_shape)
    assert "re.compile" not in bulk
    assert bulk.count("re.search(") == 1  # the family verb's own pattern, passed in
