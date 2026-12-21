"""Issue 2747 part 1: the floor's to-do context is the list the person saw.

Web's census (beta, 2026-12-20) found two floor replies that named a real row at the
wrong position. The floor was given the first rows of the store, which is not the
numbered, grouped list the person was shown.

Arch's ruling (mail 01MAB8K7S0128FR6ER74NM2JPV), part 1: when a numbered list was shown
in this session the floor's to-do context is that list, its numbers as shown, with each
line's state re-read from the person's rows this turn; when none was shown the context
says so. HOST's lines (mail 01MAB8ME206DWHM61ZN1PVZTEW): the rows are re-read scoped to
the user this turn; the same fields as today; logs carry counts only; nothing is written.

LAYER: the view builder with the to-do service replaced by a list in memory, the
formatter that writes the floor's context text, and the call in ``respond`` read from
source. No model is called: what the floor then SAYS is part 2's measured run.
"""

import inspect
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

from services.intent_service import conversation_context as cc
from services.intent_service import conversational_floor as cf
from services.intent_service import floor_shown_list as fsl
from services.intent_service.todo_handlers import TodoIntentHandlers

USER = "7c1d2f3a-2747-4a11-8b22-000000002747"
PAST = datetime(2026, 12, 19, 20, 0, tzinfo=timezone.utc)
FUTURE = datetime.now(timezone.utc) + timedelta(days=400)


def _row(text, due=None, completed=False):
    return SimpleNamespace(
        id=str(uuid4()), text=text, due_date=due, completed=completed, priority="medium"
    )


@pytest.fixture(autouse=True)
def _clean():
    cc._conversation_contexts.clear()
    yield
    cc._conversation_contexts.clear()


@pytest.fixture
def store(monkeypatch):
    """Web's shape: line 1 is four copies of "call mom"; then two single rows."""
    from services.todo.todo_management_service import TodoManagementService

    state = {
        "rows": [_row("call mom", PAST), _row("call mom", PAST), _row("call mom"), _row("call mom")]
        + [_row("zz throwaway one"), _row("zz throwaway two", FUTURE), _row("order the banner")],
        "asked_for": [],
        "raise": False,
    }

    async def _list(self, user_id, include_completed=False):
        state["asked_for"].append((user_id, include_completed))
        if state["raise"]:
            raise RuntimeError("store unavailable")
        return [t for t in state["rows"] if include_completed or not t.completed]

    async def _zone(user_id):
        return "UTC"

    monkeypatch.setattr(TodoManagementService, "list_todos", _list)
    monkeypatch.setattr("services.intent_service.context_assembler.user_timezone_name", _zone)
    return state


def _show(session_id, rows_by_line):
    TodoIntentHandlers._remember_numbered_list(
        session_id,
        USER,
        "todos",
        [line[0].id for line in rows_by_line],
        [line[0].text for line in rows_by_line],
        groups=[[t.id for t in line] for line in rows_by_line],
    )


def _grouped(state):
    r = state["rows"]
    return [r[:4], [r[4]], [r[5]], [r[6]]]


def _ctx(session_id, domain, user_id=USER):
    return cf.FloorContext(
        user_message="tell me about the second one",
        session_id=session_id,
        user_id=user_id,
        domain_context=domain,
    )


def _pending(n=5, total=7):
    return {
        "pending_todos": [
            {"text": f"store row {i}", "deadline_proximity": "none"} for i in range(n)
        ],
        "pending_todo_count": total,
    }


def _text(domain):
    return cf.ConversationalFloor(llm_client=MagicMock())._format_domain_context(domain)


# ── the view: the list as shown, each line re-read from the rows ──


@pytest.mark.asyncio
async def test_the_view_holds_the_lines_by_the_numbers_shown(store):
    _show("s1", _grouped(store))
    view = await fsl.build_shown_list_view("s1", USER)
    assert [(line["number"], line["text"], line["shown_count"]) for line in view["lines"]] == [
        (1, "call mom", 4),
        (2, "zz throwaway one", 1),
        (3, "zz throwaway two", 1),
        (4, "order the banner", 1),
    ]
    assert view["kind"] == "todos"


@pytest.mark.asyncio
async def test_the_rows_are_read_for_this_user_this_turn_done_ones_included(store):
    _show("s1", _grouped(store))
    await fsl.build_shown_list_view("s1", USER)
    assert store["asked_for"] == [(UUID(USER), True)]


@pytest.mark.asyncio
async def test_no_list_shown_is_none(store):
    assert await fsl.build_shown_list_view("s-none", USER) is None


@pytest.mark.asyncio
async def test_a_line_done_or_deleted_since_it_was_shown_says_so(store):
    _show("s1", _grouped(store))
    store["rows"][4].completed = True  # line 2 was completed after the list was shown
    del store["rows"][6]  # line 4 was deleted
    view = await fsl.build_shown_list_view("s1", USER)
    text = "\n".join(fsl.render_shown_list(view, 5))
    assert "    2. zz throwaway one: done" in text
    assert "    4. order the banner: no longer on the user's list" in text


@pytest.mark.asyncio
async def test_a_title_changed_since_it_was_shown_reads_as_it_is_now(store):
    _show("s1", _grouped(store))
    store["rows"][4].text = "zz renamed"
    view = await fsl.build_shown_list_view("s1", USER)
    assert "    2. zz renamed: open, no due date" in fsl.render_shown_list(view, 7)


# ── a partial shown list keeps the other open rows, unnumbered (Arch, on review) ──


@pytest.mark.asyncio
async def test_after_a_two_row_pick_the_rows_not_in_it_are_still_in_the_context(store):
    """Arch (mail 01MABAH0MP87S37WZVC7HSKWXQ): a two-row pick must not become the whole
    view, or "what's due this week?" on the next floor turn loses every other row."""
    r = store["rows"]
    _show("s1", [[r[4]], [r[5]]])
    ctx = await fsl.with_shown_list_view(_ctx("s1", _pending(n=5, total=7)))
    text = _text(ctx.domain_context)
    numbered, _, rest = text.partition("- OTHER OPEN TO-DOS, NOT IN THE LIST THE USER WAS SHOWN")
    assert "    1. zz throwaway one:" in numbered and "    2. zz throwaway two:" in numbered
    assert "order the banner" not in numbered and "call mom" not in numbered
    assert rest.startswith(
        " (5). They are not numbered; a position the user says never refers to these:"
    )
    assert rest.count("    • call mom: ") == 4
    assert "    • order the banner: open, no due date" in rest
    assert "PENDING TODOS" not in text and "store row" not in text


@pytest.mark.asyncio
async def test_the_other_rows_are_capped_at_the_slice_the_floor_is_given_today(store):
    r = store["rows"]
    _show("s1", [[r[4]]])
    view = await fsl.build_shown_list_view("s1", USER, others_cap=2)
    assert [row["text"] for row in view["others"]] == ["call mom", "call mom"]
    assert view["others_total"] == 6
    lines = fsl.render_shown_list(view, 7)
    assert lines[2] == (
        "- OTHER OPEN TO-DOS, NOT IN THE LIST THE USER WAS SHOWN (2 of 6). They are not "
        "numbered; a position the user says never refers to these:"
    )
    assert len(lines) == 5


@pytest.mark.asyncio
async def test_the_other_rows_come_from_the_one_read_hold_no_id_and_no_done_row(store):
    """HOST's conditions (mail 01MABAKDY4M7K7TW7RQ7JRW6PZ)."""
    r = store["rows"]
    _show("s1", [[r[4]]])
    r[6].completed = True
    view = await fsl.build_shown_list_view("s1", USER, others_cap=10)
    assert len(store["asked_for"]) == 1
    assert [row["text"] for row in view["others"]] == ["call mom"] * 4 + ["zz throwaway two"]
    for row in view["others"]:
        assert "id" not in row and set(row) == set(view["lines"][0]["copies"][0])
    text = "\n".join(fsl.render_shown_list(view, 6))
    for t in r:
        assert str(t.id) not in text


@pytest.mark.asyncio
async def test_a_shown_list_that_covers_every_open_row_has_no_other_block(store):
    _show("s1", _grouped(store))
    ctx = await fsl.with_shown_list_view(_ctx("s1", _pending()))
    assert "OTHER OPEN TO-DOS" not in _text(ctx.domain_context)


# ── the words code writes ──


@pytest.mark.asyncio
async def test_the_block_as_written(store):
    _show("s1", _grouped(store))
    lines = fsl.render_shown_list(await fsl.build_shown_list_view("s1", USER), 7)
    assert lines[0] == (
        "- THE NUMBERED LIST THE USER WAS SHOWN (4 lines), numbered as the user saw it, "
        "with each line's state read from the user's to-dos just now. The user has 7 open "
        "to-dos in all. Call each one a 'todo':"
    )
    assert lines[1].startswith(
        "    1. call mom (×4 when shown), one state per copy: open, OVERDUE, was due 2026-12-19"
    )
    assert lines[1].endswith("; open, no due date; open, no due date")
    assert lines[2] == "    2. zz throwaway one: open, no due date"
    assert lines[3] == f"    3. zz throwaway two: open, due {FUTURE.date().isoformat()}"
    assert lines[4] == "    4. order the banner: open, no due date"
    assert len(lines) == 5


def test_a_list_of_reminders_keeps_its_word():
    assert fsl.shown_list_header(1, None, "due reminders").endswith("Call each one a 'reminder':")
    assert "(1 line)" in fsl.shown_list_header(1, None, "todos")


def test_the_no_list_fact_as_written():
    assert fsl.NO_LIST_SHOWN_FACT == (
        "  - No numbered list has been shown to the user in this conversation. The to-dos "
        "above are not numbered and are not in the order the user would see them."
    )


# ── the census's two false sentences, at the layer code controls ──


@pytest.mark.asyncio
async def test_after_show_my_to_dos_the_second_line_is_the_one_the_person_saw(store):
    """Census group B: "tell me about the second one" was answered with line 3's title.
    The floor is now given the list by its shown numbers, and the store's first rows
    (where the second row is a copy of line 1) are not given at all."""
    _show("s1", _grouped(store))
    ctx = await fsl.with_shown_list_view(_ctx("s1", _pending()))
    text = _text(ctx.domain_context)
    assert "    2. zz throwaway one:" in text and "    3. zz throwaway two:" in text
    assert "store row" not in text and "Pending todo" not in text
    assert "PENDING TODOS" not in text


@pytest.mark.asyncio
async def test_with_no_list_shown_the_context_says_the_rows_are_not_the_persons_order(store):
    """Census group A: "the one at the bottom" was answered with the fifth store row."""
    ctx = await fsl.with_shown_list_view(_ctx("s-new", _pending()))
    text = _text(ctx.domain_context)
    assert "PENDING TODOS (7)" in text and "store row 4" in text
    assert text.count(fsl.NO_LIST_SHOWN_FACT) == 1
    assert text.index("store row 4") < text.index(fsl.NO_LIST_SHOWN_FACT)
    assert "THE NUMBERED LIST THE USER WAS SHOWN" not in text


# ── when it acts, and what it never does ──


@pytest.mark.asyncio
async def test_a_turn_with_no_to_do_context_is_left_alone(store):
    _show("s1", _grouped(store))
    ctx = _ctx("s1", {"projects": []})
    assert await fsl.with_shown_list_view(ctx) is ctx
    assert store["asked_for"] == []


@pytest.mark.asyncio
async def test_a_turn_whose_lookup_was_not_run_keeps_its_measured_context(store):
    """Issues 2683 and 2698: that turn's directive names the PENDING TODOS block and its
    counts. Replacing the block under it would change a measured prompt."""
    from services.intent_service.unrun_query_action import MARKER

    _show("s1", _grouped(store))
    ctx = _ctx("s1", {**_pending(), MARKER: True})
    assert await fsl.with_shown_list_view(ctx) is ctx
    assert store["asked_for"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("session_id, user_id", [("", USER), ("s1", None)])
async def test_no_session_or_no_user_is_left_alone(store, session_id, user_id):
    ctx = _ctx(session_id, _pending(), user_id=user_id)
    assert await fsl.with_shown_list_view(ctx) is ctx


@pytest.mark.asyncio
async def test_the_gathered_context_is_never_mutated(store):
    _show("s1", _grouped(store))
    domain = _pending()
    before = dict(domain)
    ctx = await fsl.with_shown_list_view(_ctx("s1", domain))
    assert domain == before and fsl.SHOWN_LIST_KEY not in domain
    assert fsl.SHOWN_LIST_KEY in ctx.domain_context


@pytest.mark.asyncio
async def test_a_failed_read_claims_neither_fact(store):
    _show("s1", _grouped(store))
    store["raise"] = True
    ctx = _ctx("s1", _pending())
    out = await fsl.with_shown_list_view(ctx)
    assert out is ctx
    text = _text(out.domain_context)
    assert "PENDING TODOS (7)" in text
    assert fsl.NO_LIST_SHOWN_FACT not in text and "THE NUMBERED LIST" not in text


def test_a_context_with_neither_key_is_written_as_before():
    text = _text(_pending())
    assert "PENDING TODOS (7)" in text and "store row 0" in text
    assert fsl.NO_LIST_SHOWN_FACT not in text and "THE NUMBERED LIST" not in text


@pytest.mark.asyncio
async def test_an_empty_to_do_context_keeps_its_own_words(store):
    """Zero open to-dos is its own verified fact (#1544); the shown list does not replace it."""
    _show("s1", _grouped(store))
    ctx = await fsl.with_shown_list_view(_ctx("s1", {"pending_todos": [], "pending_todo_count": 0}))
    assert "THE NUMBERED LIST THE USER WAS SHOWN" not in _text(ctx.domain_context)


def test_the_floor_attaches_the_view_before_it_writes_its_prompt():
    src = inspect.getsource(cf.ConversationalFloor.respond)
    assert src.count("ctx = await with_shown_list_view(ctx)") == 1
    assert src.index("with_shown_list_view(ctx)") < src.index("_get_system_prompt(ctx)")


def test_the_module_reads_no_message_and_writes_nothing():
    """Grounding only: no word of the message is read, no store is written."""
    src = inspect.getsource(fsl)
    code = src.split('"""', 2)[2]
    for name in ("user_message", "original_message", "re.compile", "import re"):
        assert name not in code
    for call in ("delete_todo", "complete_todo", "create_todo", "update_todo", "set_pending_offer"):
        assert call not in code


def test_the_log_line_carries_counts_and_no_title():
    src = inspect.getsource(fsl.with_shown_list_view)
    log = src[src.index('"floor_shown_list_attached"') :]
    log = log[: log.index("\n    )\n")]  # the whole call, to its closing line
    assert log.count("=") == 4  # session id, a boolean and two counts; nothing else
    assert "text" not in log and "title" not in log and "lines=len(" in log
    assert "others=len(" in log


def test_the_no_list_fact_never_says_the_list_failed_to_arrive():
    """Arch and CXO, 2026-12-20 (mail 01MABEKPNBM16X1GFTB8856HG4): the floor, given five
    rows of 29, told a person "the full list didn't come through". The fact says only
    that no numbered list was shown; it never says a list failed, is missing or did not
    load."""
    fact = fsl.NO_LIST_SHOWN_FACT.lower()
    for words in ("come through", "fail", "missing", "load", "error", "unavailable"):
        assert words not in fact
