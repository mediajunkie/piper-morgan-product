"""Issue 2744: two list replies showed every open row.

CXO (mail 01MAB3WG94QPHVJ324BN50W7M4): the same cap as every other list, ten rows and
"…and N more." as its own paragraph (issue 2739's form).

1. Clear by a number the list does not hold (``reminder_clear``'s out-of-range reply).
2. The one-at-a-time delete list (``delete_cap`` and the armed pick), first ask and re-ask.

In both, what is armed and what is recorded as the session's numbered list are the rows
shown, so a number can never bind a row the person did not see.

LAYER: the functions that write the two replies; the pick's answer turn and its bare-yes
landing called directly; one whole turn through ``process_intent`` for the clear reply
(the 2735 clear file's harness). No model call; not a served chat.
"""

from types import SimpleNamespace

import pytest

from services.intent_service import delete_cap
from services.intent_service import delete_todo_pick as dtp
from services.intent_service.reminder_copy import overflow_line
from tests.unit.services.intent_service import test_overdue_copy_clear_2735 as h

_HEAD = "I can delete one to-do at a time for now. You asked about these:"
_USER = h._USER


def _titles(n):
    return [f"row {i}" for i in range(1, n + 1)]


def _numbered(text):
    return [line for line in text.split("\n") if line[:1].isdigit() or line.startswith("(")]


def _paragraphs(text):
    return text.split("\n\n")


class _Offers:
    """A one-slot offer store, as the pick uses it."""

    def __init__(self):
        self.record = None

    def set_pending_offer(self, session_id, record, user_id=None):
        self.record = record

    def peek_pending_offer(self, session_id, user_id=None):
        return self.record


# ── the words ──


def test_the_overflow_paragraph_is_2739s():
    assert overflow_line(21) == "\n…and 21 more."
    assert dtp.hidden_rows_paragraph(21) == "\n\n…and 21 more."
    assert dtp.hidden_rows_paragraph(0) == ""


# ── reply 2, unarmed: the statement ──


def test_the_unarmed_list_shows_ten_rows_and_counts_the_rest():
    text = delete_cap.capped_delete_reply(_titles(31), "todo")
    assert _numbered(text) == [f'{i}. "row {i}"' for i in range(1, 11)]
    assert _paragraphs(text) == [
        _HEAD + "\n" + "\n".join(f'{i}. "row {i}"' for i in range(1, 11)),
        "…and 21 more.",
        'Nothing has been changed. Ask me to delete one by name, like "delete to-do call mom".',
    ]


@pytest.mark.parametrize("n", [2, 10])
def test_ten_rows_or_fewer_read_as_before(n):
    text = delete_cap.capped_delete_reply(_titles(n), "todo")
    assert len(_numbered(text)) == n
    assert "more." not in text


def test_the_unarmed_list_keeps_copy_counts_on_the_rows_shown():
    text = delete_cap.capped_delete_reply(_titles(12), "todo", copies=[3] + [1] * 11)
    assert '1. "row 1" (×3)' in text
    assert "…and 2 more." in text


def test_the_recorded_list_is_the_ten_rows_shown(monkeypatch):
    from services.intent_service.todo_handlers import TodoIntentHandlers

    seen = {}

    def _remember(session_id, user_id, kind, ids, texts, groups=None):
        seen.update(ids=ids, texts=texts)

    monkeypatch.setattr(TodoIntentHandlers, "_remember_numbered_list", staticmethod(_remember))
    delete_cap.remember_capped_list("s", _USER, list(range(31)), _titles(31), "todos")
    assert seen["ids"] == [str(i) for i in range(10)]
    assert seen["texts"] == _titles(10)


# ── reply 2, armed: the pick ──


def _arm(n, labels=None):
    offers = _Offers()
    question = dtp.arm_capped_delete_pick(
        "delete the row to-do",
        "s",
        _USER,
        "todo",
        [f"id-{i}" for i in range(1, n + 1)],
        _titles(n),
        [None] * n,
        [1] * n,
        [[f"id-{i}"] for i in range(1, n + 1)],
        labels,
        offers,
    )
    return question, offers


def test_the_armed_list_shows_ten_rows_and_counts_the_rest():
    question, offers = _arm(31)
    assert _paragraphs(question) == [
        _HEAD + "\n" + "\n".join(f'{i}. "row {i}"' for i in range(1, 11)),
        "…and 21 more.",
        dtp.CAPPED_PICK_QUESTION_TAIL,
    ]
    assert offers.record["question"] == question


def test_the_pick_is_armed_over_the_ten_rows_shown_and_no_others():
    _, offers = _arm(31)
    payload = offers.record["pending_action"]
    assert payload["pick_ids"] == [f"id-{i}" for i in range(1, 11)]
    assert payload["pick_texts"] == _titles(10)
    assert payload["pick_line_ids"] == [[f"id-{i}"] for i in range(1, 11)]
    assert len(payload["pick_due"]) == 10 and len(payload["pick_copies"]) == 10
    assert payload["pick_hidden"] == 21


def test_kept_numbers_are_cut_with_their_rows():
    labels = list(range(3, 34))  # 31 kept numbers, none of them 1..n
    question, offers = _arm(31, labels=labels)
    assert offers.record["pending_action"]["pick_labels"] == labels[:10]
    assert _numbered(question) == [f'({n}) "row {i}"' for i, n in enumerate(labels[:10], 1)]
    assert "\n\n…and 21 more.\n\n" in question


def test_a_list_of_ten_or_fewer_is_armed_as_before():
    question, offers = _arm(3)
    assert question == dtp.capped_pick_question(_titles(3), "todo", copies=[1, 1, 1])
    assert "more." not in question
    assert offers.record["pending_action"]["pick_hidden"] is None
    assert len(offers.record["pending_action"]["pick_ids"]) == 3


# ── reply 2, the re-asks ──


def _intent_service(offers):
    return SimpleNamespace(workflow_offer_service=offers)


@pytest.mark.asyncio
async def test_a_bare_yes_repeats_ten_rows_and_the_count():
    """Web's second sighting: ``Just so I get it right:`` with all 31 rows."""
    _, offers = _arm(31)
    armed = offers.record
    out = await dtp.run_clarify_delete_todo_pick_workflow(
        "s",
        _USER,
        {"pending_action": armed["pending_action"], "intent_service": _intent_service(offers)},
    )
    text = out.message if hasattr(out, "message") else out["message"]
    assert text.startswith("Just so I get it right:\nWhich to-do should I delete?\n1. ")
    assert len(_numbered(text)) == 10
    assert "\n\n…and 21 more.\n\n" in text
    assert offers.record["pending_action"]["pick_hidden"] == 21
    assert len(offers.record["pending_action"]["pick_ids"]) == 10


@pytest.mark.asyncio
async def test_an_unresolved_answer_re_asks_with_ten_rows_and_the_count():
    _, offers = _arm(31)
    armed = offers.record
    offers.record = None  # the pop seam has taken it
    out = await dtp.handle_delete_todo_pick_turn(
        armed, "the purple one", "s", _USER, _intent_service(offers)
    )
    assert out is not None
    text = out["message"]
    assert text.startswith("Still not sure which to-do you mean — you have:")
    assert len(_numbered(text)) == 10
    assert "\n\n…and 21 more.\n\n" in text
    payload = offers.record["pending_action"]
    assert payload["pick_reasked"] is True
    assert payload["pick_hidden"] == 21 and len(payload["pick_ids"]) == 10


@pytest.mark.asyncio
async def test_a_number_past_the_ten_shown_binds_nothing():
    """Row 11 was not shown: "11" is not an answer to this question."""
    _, offers = _arm(31)
    armed = offers.record
    offers.record = None
    out = await dtp.handle_delete_todo_pick_turn(armed, "11", "s", _USER, _intent_service(offers))
    assert out is not None
    assert out["message"].startswith("Still not sure which to-do you mean — you have:")
    assert out["intent_data"].get(dtp.PICK_PENDING_FLAG) is True


def test_every_re_arm_in_the_answer_turn_carries_the_hidden_count():
    """A re-arm that dropped the count would repeat the list without "…and N more."."""
    import inspect

    src = inspect.getsource(dtp.handle_delete_todo_pick_turn)
    assert src.count("overdue_subset=subset_pick,") == src.count("hidden=hidden,\n") - src.count(
        "tail=kept_tail,\n        hidden=hidden,\n"
    )
    # Six re-arms since issue 2758 added the re-ask for a number given to a record
    # whose labels were rejected. It carries the count like the other five (the
    # equality above is the property; this is the census of sites).
    assert src.count("overdue_subset=subset_pick,") == 6


# ── reply 1: clear by a number the list does not hold ──


def _thirteen(monkeypatch, meaning):
    from services.intent_service.todo_handlers import TodoIntentHandlers

    state = h._store(monkeypatch, (h._LATER,) * 4, meaning)
    state["todos"] = [h._todo(f"row {i}", h._LATER) for i in range(1, 14)]
    rows = state["todos"]
    TodoIntentHandlers._remember_numbered_list(
        state["sid"],
        _USER,
        "todos",
        [t.id for t in rows],
        [t.text for t in rows],
        groups=[[t.id] for t in rows],
    )
    return state


@pytest.mark.asyncio
@pytest.mark.parametrize("meaning", [h.VALUE_DELETE, None], ids=["clear-means-delete", "unset"])
async def test_clear_by_a_missing_number_shows_ten_rows_and_counts_the_rest(monkeypatch, meaning):
    """Web's first sighting: ``You have 31:`` and 31 rows. The head is the one complete
    and delete say (CXO 12-20), ending ``Here they are:`` with no count."""
    state = _thirteen(monkeypatch, meaning)
    service = h._service()
    out = await h._turn(service, state, "clear to-do 99")
    paragraphs = _paragraphs(out.message)
    assert paragraphs[0] == (
        "There's no number 99 in your to-dos. Here they are:\n"
        + "\n".join(f"{i}. row {i}" for i in range(1, 11))
    )
    assert paragraphs[1] == "…and 3 more."
    assert paragraphs[2] == dtp.shown_rows_question(dtp.VERB_CLEAR)
    assert len(paragraphs) == 3
    assert state["completed"] == [] and state["deleted"] == []


@pytest.mark.asyncio
async def test_clear_by_a_missing_number_arms_and_records_the_ten_rows_shown(monkeypatch):
    state = _thirteen(monkeypatch, h.VALUE_DELETE)
    service = h._service()
    await h._turn(service, state, "clear to-do 99")
    shown_ids = [t.id for t in state["todos"][:10]]
    payload = h._armed(service, state)["pending_action"]
    assert payload["pick_ids"] == shown_ids
    recorded = dtp.last_numbered_list(state["sid"], _USER)
    assert [str(i) for i in recorded.ids] == shown_ids


@pytest.mark.asyncio
async def test_clear_by_a_missing_number_on_a_short_list_says_the_same_head(
    monkeypatch,
):
    """Six rows on two lines: no cap, no count paragraph; the same head, and no line
    count said as a to-do count (issue 2677's rule)."""
    state = h._store(monkeypatch, (h._LATER,) * 4, h.VALUE_DELETE)
    from services.intent_service.todo_handlers import TodoIntentHandlers

    t = state["todos"]
    TodoIntentHandlers._remember_numbered_list(
        state["sid"],
        _USER,
        "todos",
        [t[0].id, t[4].id],
        ["call mom", "call mom tomorrow"],
        groups=[[x.id for x in t[:4]], [x.id for x in t[4:]]],
    )
    out = await h._turn(h._service(), state, "clear to-do 99")
    assert out.message == (
        "There's no number 99 in your to-dos. Here they are:\n"
        "1. call mom (×4)\n2. call mom tomorrow (×2)\n\n" + dtp.shown_rows_question(dtp.VERB_CLEAR)
    )
    # The list just shown is the session's numbered list, capped or not: the armed
    # reply records nothing itself (Arch's question, 12-20).
    recorded = dtp.last_numbered_list(state["sid"], _USER)
    assert [str(i) for i in recorded.ids] == [str(t[0].id), str(t[4].id)]
    assert [[str(i) for i in g] for g in recorded.groups] == [
        [str(x.id) for x in t[:4]],
        [str(x.id) for x in t[4:]],
    ]


# ── issue 2745: "to-do" is the noun, as "todo" is ──


@pytest.mark.parametrize("noun", ["todo", "to-do", "To-Do", "reminder"])
def test_2745_the_named_target_is_read_with_either_spelling_of_the_noun(noun):
    from services.intent_service.reminder_clear import detect_clear_family_ask

    ask = detect_clear_family_ask(f"clear the zs temp b {noun}")
    assert ask is not None and ask.named_target == "zs temp b"
    assert ask.noun == ("reminder" if noun == "reminder" else "todo")


@pytest.mark.parametrize("message", ["clear my to-dos", "clear the to-dos", "clear all the todos"])
def test_2745_a_plural_ask_still_names_no_single_target(message):
    from services.intent_service.reminder_clear import detect_clear_family_ask

    ask = detect_clear_family_ask(message)
    assert ask is not None and ask.named_target is None


@pytest.mark.asyncio
@pytest.mark.parametrize("noun", ["todo", "to-do"])
async def test_2745_clear_the_named_to_do_asks_about_that_row_and_lists_nothing(monkeypatch, noun):
    """Web's sighting: with 'clear' stored as delete, the hyphenated ask listed every row
    under "I can delete one to-do at a time". Both spellings now ask about the one row."""
    state = h._store(monkeypatch, (h._LATER,) * 4, h.VALUE_DELETE)
    state["todos"] = [h._todo(f"zs temp {c}", h._LATER) for c in "abc"] + [
        h._todo(f"row {i}", h._LATER) for i in range(1, 12)
    ]
    target = next(t for t in state["todos"] if t.text == "zs temp b")
    service = h._service()
    out = await h._turn(service, state, f"clear the zs temp b {noun}")
    assert "one to-do at a time" not in out.message and "row 1" not in out.message
    # The single-row ask as it stands today (it does not name the row; not this change's).
    assert out.message == "You've set 'clear' to mean delete — delete this to-do? (yes/no)"
    assert state["deleted"] == [] and state["completed"] == []
    await h._turn(service, state, "yes")
    assert [str(i) for i in state["deleted"]] == [str(target.id)]
    assert state["completed"] == []


@pytest.mark.parametrize(
    "message, head",
    [
        ("clear to-do 99", "There's no number 99 in your to-dos. Here they are:"),
        ("clear #99.", "There's no number 99 in your to-dos. Here they are:"),
        ("clear the twentieth to-do", "I can't find that number in your to-dos. Here they are:"),
        ("clear to-dos 98 and 99", "I can't find that number in your to-dos. Here they are:"),
    ],
)
def test_clear_miss_head_says_the_number_only_when_the_message_holds_one(message, head):
    from services.intent_service.reminder_clear import clear_miss_head

    assert clear_miss_head(message, "todos") == head
    assert "You have" not in clear_miss_head(message, "todos")


def test_clear_miss_head_keeps_the_reminder_word():
    from services.intent_service.reminder_clear import clear_miss_head

    assert clear_miss_head("clear reminder 9", "reminders") == (
        "There's no number 9 in your reminders. Here they are:"
    )
