"""Issue 2856: a pending question that can write does not survive a turn silently.

Arch's rule (mail 01MAT3X8XV4XTD3HNV6AP9JF7N), at the two places in the chat module
where a pending question meets a message that reads as a question about state:

- a registered READ took the turn: the question is released, and said so when
  answering it led to a write;
- no read took it and answering leads to a write: it is kept and restated
  ("Still pending: ...");
- answering leads to no write: kept quietly, as before.

Served on beta 2026-12-26 before this rule: an overdue-line offer was kept under a
calendar answer with nothing said, and a later "yes" completed the row.
"""

from datetime import datetime, timedelta, timezone

import pytest
from structlog.testing import capture_logs

from services.intent_service import inversion_live, released_question
from services.intent_service.released_question import RELEASE_LINE, keep_for_state_question
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)

UNRELATED = "what's on my calendar today"


def _dated(text, days):
    todo = _todo(text)
    todo.due_date = datetime.now(timezone.utc) + timedelta(days=days)
    return todo


def _pending_kind(service, session_id):
    record = service.workflow_offer_service._pending_offers.get(session_id)
    return ((record or {}).get("pending_action") or {}).get("kind") if record else None


async def _say(service, session_id, message):
    """One turn. Returns the reply and the names of the events it logged. A turn that
    reaches the model boundary (nothing pending, no fixed route) returns no reply."""
    with capture_logs() as events:
        try:
            result = await service.process_intent(
                message=message, session_id=session_id, user_id=_USER
            )
            reply = result.message
        except Exception:  # the unit run has no model; the row checks still hold
            reply = None
    return reply, [event["event"] for event in events]


def _show_the_list(session_id, rows):
    from services.consciousness.todo_consciousness import group_todo_lines
    from services.intent_service.todo_handlers import TodoIntentHandlers

    lines = group_todo_lines(rows)
    TodoIntentHandlers._remember_numbered_list(
        session_id,
        _USER,
        "todos",
        [line[0].id for line in lines],
        [line[0].text for line in lines],
        groups=[[todo.id for todo in line] for line in lines],
    )


def _routed_to_the_list_read(monkeypatch, service, message):
    """Fix the classifier's result for the next turn: the registered READ that lists
    to-dos, in the category the router gives a read (the release line is said only on
    a turn known to be a read)."""
    from types import SimpleNamespace

    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    intent = Intent(
        category=IntentCategory.QUERY,
        action="list_todos_query",
        original_message=message,
        confidence=0.95,
        context={"original_message": message},
    )

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=True,
            primary_intent=intent,
            secondary_intents=[],
        )

    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)


async def _a_read_takes_the_turn(monkeypatch, service, session_id):
    """The unrelated turn as served: the router names a registered READ for it."""

    async def _claims(*args, **kwargs):
        return "list_todos_query"  # a registered READ, as the router names on served

    real = service.intent_classifier.classify_multiple
    monkeypatch.setattr(inversion_live, "read_op_claims_turn", _claims)
    _routed_to_the_list_read(monkeypatch, service, UNRELATED)
    out = await _say(service, session_id, UNRELATED)
    monkeypatch.setattr(service.intent_classifier, "classify_multiple", real)
    return out


async def _group_line_question(monkeypatch, service, todos, line):
    session_id = _session()
    _show_the_list(session_id, todos["todos"])
    real = service.intent_classifier.classify_multiple
    _classified(monkeypatch, service, f"complete {line}", [str(line)], "complete_todo")
    reply, _ = await _say(service, session_id, f"complete {line}")
    monkeypatch.setattr(service.intent_classifier, "classify_multiple", real)
    assert "Complete one, or both?" in reply
    return session_id


# kind -> (landing it is armed with, how a valid answer writes in the answer turn).
# "yes": a bare "yes" writes; the landing is registered READ and declares
#   ``answer_writes_on="yes"``. Dropped for a read, the person is told it is off.
# "choice": the answer names a row, a name, a time or an option, and that writes; the
#   landing declares ``answer_writes_on="choice"``. Dropped for a read, nothing is said
#   (issue 2755): a stray "yes" cannot land on it.
# "effect": the landing's own ``effect`` (or issue 2786's ``answer_leads_to``) already
#   says WRITE or DESTRUCTIVE; nothing is declared for this issue.
# "no write": at most it reads, or arms another question (named beside it).
# "unregistered": the landing is not in the registry, so there is no declaration to
#   read; listed so that registering one forces a row here.
_YES, _CHOICE, _EFFECT = "yes", "choice", "effect"
_NO_WRITE, _UNREGISTERED = "no write", "unregistered"
KIND_LANDINGS = {
    "add_project_confirm_question": ("clarify_add_project_confirm", _YES),
    "add_project_name_question": ("clarify_add_project_name", _CHOICE),
    "add_project_offer_question": ("offer_add_project", _NO_WRITE),  # arms the name question
    "complete_overdue_copy_confirm": ("confirm_complete_overdue_copy", _YES),
    "delete_todo_pick_question": ("clarify_delete_todo_pick", _CHOICE),  # the complete verb
    "destructive_action_confirmation": ("confirm_pending_action", _EFFECT),
    "drafted_issue": ("confirm_pending_action", _EFFECT),
    "ftux_interview_question": ("ftux_interview", _UNREGISTERED),
    "issue_repo_question": ("confirm_pending_action", _EFFECT),
    "link_repo_project_question": ("clarify_link_repo_project", _NO_WRITE),  # arms a confirm
    "link_repo_repository_question": ("clarify_link_repo_repository", _NO_WRITE),  # arms a confirm
    "milestone_pick_question": ("clarify_milestone_pick", _NO_WRITE),  # lists issues
    "no_targets_statement_marker": ("no_targets_statement_marker", _UNREGISTERED),
    "preference_forget_pick": ("confirm_pending_action", _EFFECT),
    "project_archive_pick_question": ("clarify_project_archive_pick", _CHOICE),
    "project_todos_pick_question": ("clarify_project_todos_pick", _NO_WRITE),  # lists to-dos
    "reminder_clear_correction": ("reminder_clear_correction", _EFFECT),  # 2786
    "reminder_clear_pick_target_question": ("reminder_clear_pick_target", _CHOICE),
    "reminder_clear_verb_question": ("clarify_reminder_clear_verb", _EFFECT),  # 2786
    "reminder_task_question": ("clarify_reminder_task", _CHOICE),
    "reminder_time_question": ("clarify_reminder_time", _CHOICE),
    "standup_interview_invitation": ("standup_interview", _EFFECT),
    "todo_group_line_question": ("clarify_todo_group_line", _CHOICE),
    "todo_overdue_line_offer": ("confirm_todo_overdue_line_offer", _YES),
    "todo_project_pick_question": ("clarify_todo_project_pick", _CHOICE),
    "verify_inference": ("verify_inference", _EFFECT),
}
_CAN_WRITE = (_YES, _CHOICE, _EFFECT)
WRITE_LANDINGS = sorted({landing for landing, how in KIND_LANDINGS.values() if how in _CAN_WRITE})
YES_LANDINGS = sorted({landing for landing, how in KIND_LANDINGS.values() if how == _YES})
QUIET_LANDINGS = sorted({landing for landing, how in KIND_LANDINGS.values() if how == _NO_WRITE})
REGISTERED_LANDINGS = sorted(
    {landing for landing, how in KIND_LANDINGS.values() if how != _UNREGISTERED}
)


def _kinds_the_chat_module_branches_on():
    """Every pending-answer kind the chat module sends to a kind handler after the pop
    seam, read from its source, plus the grouped set (the census of issue 2853)."""
    import inspect
    import re

    from services.intent.intent_service import IntentService
    from services.intent_service import grouped_confirm_ordinal as gco

    src = inspect.getsource(IntentService._process_intent_internal)
    after_seam = src[src.index("drop_offer_on_principal_mismatch(") :]
    found = set()
    for cond in re.findall(r'\.get\("kind"\)\s*(?:==|in)\s*(\([^)]*\)|"[a-z_]+")', after_seam):
        found.update(re.findall(r'"([a-z_]+)"', cond))
    return found | set(gco.GROUP_ANSWER_KINDS)


def _registry():
    from services.intent_service.workflow_dispatcher import get_registered_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    return get_registered_workflows()


@pytest.fixture
def marks():
    """The turn marks start clear and are cleared after."""
    _registry()  # the read mark is set only for a registered READ
    released_question.take_released()
    yield released_question
    released_question.take_released()


def test_every_answer_kind_has_a_row_here():
    """A new kind the chat module branches on fails here until it is given a landing
    and a reading of what its answer can do."""
    assert _kinds_the_chat_module_branches_on() == set(KIND_LANDINGS)


@pytest.mark.parametrize("kind", sorted(KIND_LANDINGS))
def test_a_kind_whose_answer_can_write_has_a_landing_that_says_so(kind):
    """The census. The restate rule reads ``_answer_can_write``; the release line reads
    ``_leads_to_a_write`` on the drop and floor roads, and ``answer_writes_on == "yes"``
    when the question's own handler gave the turn to a read. A write kind with no
    declaration would be kept quietly and released with no line."""
    landing, how = KIND_LANDINGS[kind]
    entry = _registry().get(landing)
    if how == _UNREGISTERED:
        assert entry is None
        assert released_question._answer_can_write(landing) is False
        assert released_question._answer_writes_on(landing) is None
        return
    assert entry is not None, landing
    assert released_question._answer_can_write(landing) is (how in _CAN_WRITE)
    assert released_question._leads_to_a_write(landing) is (how in (_YES, _EFFECT))
    assert released_question._answer_writes_on(landing) == (how if how in (_YES, _CHOICE) else None)


def test_the_landings_declared_for_this_issue_by_name():
    """Three yes/no confirms and eight questions answered by a choice, all registered
    READ. CXO and PPM (2026-12-26): the release line goes where a bare yes can write,
    and only there. A new yes/no write confirm registered READ is added here."""
    from services.shared_types import EffectClass

    declared = {
        name: entry.answer_writes_on
        for name, entry in _registry().items()
        if entry.answer_writes_on is not None
    }
    assert all(_registry()[name].effect == EffectClass.READ for name in declared)
    assert declared == {
        "clarify_add_project_confirm": "yes",
        "confirm_complete_overdue_copy": "yes",
        "confirm_todo_overdue_line_offer": "yes",
        "clarify_add_project_name": "choice",
        "clarify_delete_todo_pick": "choice",
        "clarify_project_archive_pick": "choice",
        "clarify_reminder_task": "choice",
        "clarify_reminder_time": "choice",
        "clarify_todo_group_line": "choice",
        "clarify_todo_project_pick": "choice",
        "reminder_clear_pick_target": "choice",
    }


def test_issue_2786s_two_declarations_are_untouched():
    declared = sorted(
        name for name, entry in _registry().items() if entry.answer_leads_to is not None
    )
    assert declared == ["clarify_reminder_clear_verb", "reminder_clear_correction"]


def test_a_declaration_that_is_not_one_of_the_two_words_is_refused():
    import dataclasses

    entry = _registry()["clarify_todo_group_line"]
    with pytest.raises(ValueError, match="answer_writes_on"):
        dataclasses.replace(entry, answer_writes_on="maybe")


# --- the line when the question's own handler gave the turn to a read ------------------


@pytest.mark.parametrize("landing", REGISTERED_LANDINGS)
def test_only_a_question_a_bare_yes_answers_gets_the_line_on_a_handler_read(marks, landing):
    """Issue 2755 stands for every other kind: the list is the reply and nothing else
    is said. The picks, the one-or-all question and clear's verb question are here."""
    marks._note_yes_question_released({"workflow_type": landing, "question": "Which one?"})
    assert marks.released_this_turn() is (landing in YES_LANDINGS)


def test_a_record_with_its_own_closing_line_keeps_that_line_alone(marks, monkeypatch):
    monkeypatch.setattr(marks, "_has_own_closing_line", lambda pending_offer: True)
    marks._note_yes_question_released({"workflow_type": "confirm_todo_overdue_line_offer"})
    assert marks.released_this_turn() is False


def test_the_three_yes_landings_are_the_ones_cxo_named():
    assert YES_LANDINGS == [
        "clarify_add_project_confirm",
        "confirm_complete_overdue_copy",
        "confirm_todo_overdue_line_offer",
    ]


# --- the census reads each question as it is rendered ----------------------------------


def _rendered_asks():
    """landing -> the questions its record can hold, each rendered by the code that
    renders it for a person. Arch (mail 01MATA6GXEG7DQG7P3ZKNTVPRN): the declaration is
    checked against the ask's own form here, in a test, and never at run time."""
    from services.intent_service import add_project_clarify as apc
    from services.intent_service import delete_todo_pick as dtp
    from services.intent_service import overdue_copy_complete as occ
    from services.intent_service import overdue_line_offer as olo
    from services.intent_service import project_archive_pick as pap
    from services.intent_service import reminder_clear as rc
    from services.intent_service import todo_handlers as th
    from services.intent_service import todo_line_pick as tlp
    from services.intent_service import todo_project_attach as tpa
    from services.intent_service import write_confirm_words as wcw

    return {
        "clarify_add_project_confirm": [apc._add_project_confirm_question("Launch")],
        "confirm_complete_overdue_copy": [
            occ.grouped_overdue_complete_confirm_question("review prs", 2, "todo")
        ],
        "confirm_todo_overdue_line_offer": [
            olo.offer_question(1, 1, ""),
            olo.offer_question(1, 3, ""),
            olo.offer_question(None, 1, "Sun, Dec 20"),
            olo.offer_question(None, 3, "Sun, Dec 20"),
            olo.offer_question_again(1, 1, ""),
        ],
        "clarify_add_project_name": [
            wcw.ADD_PROJECT_NAME_QUESTION,
            apc.ADD_PROJECT_ACCEPT_NAME_QUESTION,
        ],
        "clarify_delete_todo_pick": [
            dtp.render_pick_question("todo", ["call mom", "call dad"]),
            dtp.render_pick_question("todo", ["call mom", "call dad"], verb=dtp.VERB_COMPLETE),
            dtp.render_pick_question("todo", ["call mom", "call dad"], reasked=True),
        ],
        "clarify_project_archive_pick": [pap.render_several(["Launch", "Launch (2)"])],
        "clarify_reminder_task": [th._TASK_REASK_TAIL],
        "clarify_reminder_time": [
            th._TIME_ASK,
            th._TIME_REASK_TAIL,
            wcw.REMINDER_TIME_BEFORE_CONSENT_QUESTION.format(text="call mom"),
        ],
        "clarify_todo_group_line": [
            tlp.render_group_line_question(tlp.VERB_COMPLETE, "review prs", 2),
            tlp.render_group_line_question(tlp.VERB_COMPLETE, "review prs", 3),
        ],
        "clarify_todo_project_pick": [tpa.render_several(["Launch", "Launch (2)"], ["call mom"])],
        "reminder_clear_pick_target": [rc.overdue_subset_question(["call mom", "call dad"])],
    }


def _is_a_yes_no_ask(ask):
    """The two forms a yes/no question ends with in this product."""
    return ask.rstrip().endswith(("(yes/no)", "Say yes or no."))


def test_every_declared_landing_has_its_question_rendered_here():
    declared = {n for n, e in _registry().items() if e.answer_writes_on is not None}
    assert set(_rendered_asks()) == declared


@pytest.mark.parametrize("landing", sorted(_rendered_asks()))
def test_the_declaration_matches_the_form_of_the_question(landing):
    """ "yes" exactly when every rendered ask is a yes/no question; "choice" exactly
    when none is. A landing whose asks are mixed fails: it needs a ruling."""
    asks = _rendered_asks()[landing]
    forms = {_is_a_yes_no_ask(ask) for ask in asks}
    assert len(forms) == 1, asks
    expected = "yes" if forms == {True} else "choice"
    assert _registry()[landing].answer_writes_on == expected, asks


# --- the helper the chat module calls ---------------------------------------------------

ASK = "Line 1 is the overdue one. Complete it? (yes/no)"


@pytest.mark.parametrize("landing", WRITE_LANDINGS)
def test_a_read_that_took_the_turn_releases_a_write_question(marks, landing):
    marks.note_read_claimed("list_todos_query")
    assert marks.read_claimed_this_turn()
    assert keep_for_state_question(landing, {"workflow_type": landing, "question": ASK}) == (
        False,
        None,
    )


@pytest.mark.parametrize("landing", WRITE_LANDINGS)
def test_a_state_question_keeps_a_write_question_and_restates_it(marks, landing):
    assert keep_for_state_question(landing, {"workflow_type": landing, "question": ASK}) == (
        True,
        f"Still pending: {ASK}",
    )


@pytest.mark.parametrize("landing", WRITE_LANDINGS)
def test_a_write_question_with_no_stored_ask_is_not_kept(marks, landing):
    assert keep_for_state_question(landing, {"workflow_type": landing}) == (False, None)


@pytest.mark.parametrize("landing", QUIET_LANDINGS)
def test_a_question_that_leads_to_no_write_is_kept_quietly(marks, landing):
    assert keep_for_state_question(landing, {"workflow_type": landing, "question": ASK}) == (
        True,
        None,
    )


@pytest.mark.parametrize("landing", QUIET_LANDINGS + WRITE_LANDINGS)
def test_a_read_that_took_the_turn_releases_any_question(marks, landing):
    marks.note_read_claimed("list_todos_query")
    assert keep_for_state_question(landing, {"question": ASK}) == (False, None)


def test_the_standup_asks_stay_quiet(marks):
    """``say=False``: CXO's per-tier rule of 2026-09-10 for the two standup asks."""
    assert keep_for_state_question("standup_interview", {"question": ASK}, say=False) == (
        True,
        None,
    )
    marks.note_read_claimed("list_todos_query")
    assert keep_for_state_question("standup_interview", {"question": ASK}, say=False) == (
        False,
        None,
    )


def test_a_write_named_by_the_router_is_not_a_read_claim(marks):
    """HOST's line from issue 2755 still holds: only a registered READ sets the mark,
    so a write the router named never releases a question here."""
    marks.note_read_claimed("complete_todo")
    assert not marks.read_claimed_this_turn()
    assert keep_for_state_question("clarify_todo_group_line", {"question": ASK})[0] is True


# --- through process_intent -------------------------------------------------------


async def _overdue_offer(monkeypatch, service, todos):
    todos["todos"] = [
        _dated("review prs", -5),
        _todo("review prs"),
        _todo("review prs"),
        _todo("book the venue"),
    ]
    session_id = await _group_line_question(monkeypatch, service, todos, 2)
    reply, _ = await _say(service, session_id, "the overdue one")
    assert reply.endswith("Line 1 is the overdue one. Complete it? (yes/no)")
    return session_id


@pytest.mark.asyncio
async def test_the_served_case_the_offer_is_released_and_a_later_yes_completes_nothing(
    monkeypatch, service, todos
):
    """Web's case 4 on beta, 2026-12-26."""
    session_id = await _overdue_offer(monkeypatch, service, todos)
    reply, events = await _a_read_takes_the_turn(monkeypatch, service, session_id)
    assert "todo_overdue_line_offer_command_released" in events
    assert "state_question_pending_released" in events
    assert "armed_offer_survives_state_question" not in events
    assert reply.startswith(RELEASE_LINE)
    assert "Still pending" not in reply
    assert _pending_kind(service, session_id) is None
    await _say(service, session_id, "yes")
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_an_unrelated_question_restates_the_one_or_both_question(monkeypatch, service, todos):
    """On this message the question's handler hands the turn on with no read claimed
    (it has a read check of its own, which names no read here), so the generic branch
    reads the turn: the question is kept and said again under the answer. Before this
    change it was kept with nothing said, and a later "both" completed two rows the
    person had not been asked about that turn."""
    todos["todos"] = [_todo("review prs"), _todo("review prs"), _todo("book the venue")]
    session_id = await _group_line_question(monkeypatch, service, todos, 1)
    reply, events = await _a_read_takes_the_turn(monkeypatch, service, session_id)
    assert "armed_offer_survives_state_question" in events
    assert reply.endswith(
        'Still pending: "review prs" is on your list 2 times. Complete one, or both?'
    )
    assert RELEASE_LINE not in reply
    assert _pending_kind(service, session_id) == "todo_group_line_question"
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_a_state_question_with_no_read_claim_restates_the_one_or_both_question(
    monkeypatch, service, todos
):
    todos["todos"] = [_todo("review prs"), _todo("review prs"), _todo("book the venue")]
    session_id = await _group_line_question(monkeypatch, service, todos, 1)
    real = service.intent_classifier.classify_multiple
    _routed_to_the_list_read(monkeypatch, service, "how many to-dos do I have?")
    reply, events = await _say(service, session_id, "how many to-dos do I have?")
    monkeypatch.setattr(service.intent_classifier, "classify_multiple", real)
    assert "armed_offer_survives_state_question" in events
    assert reply.endswith(
        'Still pending: "review prs" is on your list 2 times. Complete one, or both?'
    )
    assert RELEASE_LINE not in reply
    assert _pending_kind(service, session_id) == "todo_group_line_question"
    assert todos["completed"] == []
    reply, _ = await _say(service, session_id, "both")
    assert todos["completed"] == ["review prs", "review prs"]


@pytest.mark.asyncio
async def test_the_delete_confirm_is_unchanged(monkeypatch, service, todos):
    session_id = _session()
    _show_the_list(session_id, todos["todos"])  # issue 2873: a number binds a shown line
    real = service.intent_classifier.classify_multiple
    _classified(monkeypatch, service, "delete 2", ["2"], "delete_todo")
    reply, _ = await _say(service, session_id, "delete 2")
    monkeypatch.setattr(service.intent_classifier, "classify_multiple", real)
    assert reply == 'Delete the to-do "renew the domain"? (yes/no)'
    reply, events = await _a_read_takes_the_turn(monkeypatch, service, session_id)
    assert "confirm_state_question_ask_rerendered" in events
    assert reply.endswith('Still pending: Delete the to-do "renew the domain"? (yes/no)')
    assert _pending_kind(service, session_id) == "destructive_action_confirmation"
    assert todos["deleted"] == []


async def _overdue_copy_confirm(monkeypatch):
    from tests.unit.services.intent_service import test_overdue_copy_complete_2735 as t2735

    state = t2735._store(
        monkeypatch, mom=(t2735._past(19), t2735._LATER, t2735._past(19), t2735._LATER)
    )
    service = t2735._service()
    await t2735._pick(service, state)
    ask = await t2735._turn(service, state, "the overdue one")
    assert ask.message.endswith(t2735._SAME_DAY)

    async def _claims(*args, **kwargs):
        return "list_todos_query"

    monkeypatch.setattr(inversion_live, "read_op_claims_turn", _claims)
    return t2735, service, state


@pytest.mark.asyncio
async def test_the_overdue_copy_confirm_dropped_for_a_read_says_the_line(monkeypatch):
    """The second yes/no confirm (Arch, mail 01MAT9GD2P58PKAPDMJG9867NB). Its handler
    asks no router: a command that is neither yes nor no goes to the drop, where the
    read is made (issue 2771). The line is said there because the landing declares
    that a bare yes writes. Before this issue the landing read as READ and the list
    came alone."""
    t2735, service, state = await _overdue_copy_confirm(monkeypatch)
    command = "show my to-dos"
    _routed_to_the_list_read(monkeypatch, service, command)
    out = await t2735._turn(service, state, command)
    assert out.message.startswith(RELEASE_LINE), out.message
    assert "Still pending" not in out.message
    assert t2735._armed(service, state) is None
    await t2735._turn(service, state, "yes")
    assert state["completed"] == []


@pytest.mark.asyncio
async def test_the_overdue_copy_confirm_is_restated_under_a_question_about_state(monkeypatch):
    """Web's kind of message reads as a question about state on this confirm, and its
    handler claims no read. So it is kept and restated under the answer: the person
    sees what a yes would still do."""
    t2735, service, state = await _overdue_copy_confirm(monkeypatch)
    _routed_to_the_list_read(monkeypatch, service, UNRELATED)
    out = await t2735._turn(service, state, UNRELATED)
    assert out.message.endswith(f"Still pending: {t2735._SAME_DAY}"), out.message
    assert RELEASE_LINE not in out.message
    kind = ((t2735._armed(service, state) or {}).get("pending_action") or {}).get("kind")
    assert kind == "complete_overdue_copy_confirm"


# --- the failure direction (Arch's condition 1, HOST's note) ----------------------------


def test_a_failure_inside_the_helper_releases_the_question(marks, monkeypatch):
    def _boom(workflow_type):
        raise RuntimeError("forced")

    monkeypatch.setattr(marks, "_answer_can_write", _boom)
    assert keep_for_state_question(
        "confirm_todo_overdue_line_offer", {"question": "Complete it? (yes/no)"}
    ) == (False, None)


@pytest.mark.asyncio
async def test_a_forced_failure_on_a_state_question_leaves_no_record_armed(monkeypatch):
    """Through ``process_intent``: the overdue-copy confirm under a question about
    state, with the helper made to fail. Nothing stays armed and a later yes completes
    nothing (before this condition the record was kept with nothing said)."""
    t2735, service, state = await _overdue_copy_confirm(monkeypatch)

    def _boom(workflow_type):
        raise RuntimeError("forced")

    monkeypatch.setattr(released_question, "_answer_can_write", _boom)
    _routed_to_the_list_read(monkeypatch, service, UNRELATED)
    out = await t2735._turn(service, state, UNRELATED)
    assert "Still pending" not in out.message
    assert t2735._armed(service, state) is None
    await t2735._turn(service, state, "yes")
    assert state["completed"] == []


# --- the handlers that claim a read (Arch: loud, not remembered) ------------------------

# Every module under services/ that calls ``note_read_claimed``, with the answer kinds
# whose handler lives there and what each landing declares. A handler-claimed read
# releases a question with the line only when its landing declares "yes"; a WRITE
# landing that declares nothing would be released with no line. So a new claimer fails
# here until its row says which it is.
READ_CLAIMERS = {
    "services/intent_service/released_question.py": "the function itself, and the read at the drop",
    "services/intent_service/first_contact.py": "no pending question: the first-contact line",
    "services/intent_service/todo_handlers.py": "no pending question: a list read",
    "services/intent_service/clear_todos.py": ["clarify_reminder_clear_verb"],
    "services/intent_service/reminder_clear.py": [
        "reminder_clear_pick_target",
        "reminder_clear_correction",
    ],
    "services/intent_service/delete_todo_pick.py": ["clarify_delete_todo_pick"],
    "services/intent_service/todo_line_pick.py": ["clarify_todo_group_line"],
    "services/intent_service/grouped_confirm_ordinal.py": "the grouped confirms: each says its own line (note_released)",
    "services/intent_service/overdue_line_offer.py": ["confirm_todo_overdue_line_offer"],
}


def test_the_modules_that_claim_a_read_are_the_listed_ones():
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    found = subprocess.run(
        ["git", "grep", "-l", "note_read_claimed(", "--", "services"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert sorted(found) == sorted(READ_CLAIMERS), (
        "a module newly claims a read for a pending question: add its row, and say "
        'whether its landing declares answer_writes_on="yes"'
    )


@pytest.mark.parametrize(
    "landing",
    sorted(name for row in READ_CLAIMERS.values() if isinstance(row, list) for name in row),
)
def test_no_read_claiming_handler_answers_an_undeclared_write_landing(landing):
    """The risk PPM named: a handler that claims a read on a landing registered WRITE
    with no declaration would release it with no line. Each landing a claimer answers
    is either READ and declared, or one of issue 2786's two (their own effect or
    ``answer_leads_to`` gives the line on the other roads, and 2755 rules their read)."""
    from services.shared_types import EffectClass

    entry = _registry()[landing]
    if landing in ("clarify_reminder_clear_verb", "reminder_clear_correction"):
        assert entry.answer_leads_to in (EffectClass.WRITE, EffectClass.DESTRUCTIVE)  # 2786
        return
    assert entry.effect == EffectClass.READ
    assert entry.answer_writes_on in ("yes", "choice")


# --- the add-project confirm, the third "yes" kind (PPM, Arch's condition 2) -----------


async def _add_project_confirm(monkeypatch, service):
    """Arm the confirm with the record the product builds, and record any create."""
    from services.intent_service.add_project_clarify import build_add_project_confirm_offer

    session_id = _session()
    created = []

    async def _create(name=None, **kwargs):
        created.append(name)
        return {"message": f"Created {name}.", "intent_data": {}}

    monkeypatch.setattr(service.canonical_handlers, "_create_or_report_project", _create)
    offer = build_add_project_confirm_offer("Apollo", None, _USER, "add a project")
    service.workflow_offer_service.set_pending_offer(session_id, offer, user_id=_USER)
    assert _pending_kind(service, session_id) == "add_project_confirm_question"
    return session_id, created


@pytest.mark.asyncio
async def test_the_add_project_confirm_dropped_for_a_read_says_the_line(
    monkeypatch, service, todos
):
    session_id, created = await _add_project_confirm(monkeypatch, service)

    async def _claims(*args, **kwargs):
        return "list_todos_query"  # the drop's one router read names a registered READ

    monkeypatch.setattr(inversion_live, "read_op_claims_turn", _claims)
    _routed_to_the_list_read(monkeypatch, service, "show my to-dos")
    reply, _ = await _say(service, session_id, "show my to-dos")
    assert reply is not None and reply.startswith(RELEASE_LINE), reply
    assert "Still pending" not in reply
    assert _pending_kind(service, session_id) is None
    await _say(service, session_id, "yes")
    assert created == []


@pytest.mark.asyncio
async def test_the_add_project_confirm_is_restated_under_a_question_about_state(
    monkeypatch, service, todos
):
    session_id, created = await _add_project_confirm(monkeypatch, service)
    _routed_to_the_list_read(monkeypatch, service, UNRELATED)
    reply, _ = await _say(service, session_id, UNRELATED)
    assert reply is not None and reply.endswith(
        'Still pending: Add a project called "Apollo"? (yes/no)'
    ), reply
    assert RELEASE_LINE not in reply
    assert _pending_kind(service, session_id) == "add_project_confirm_question"
    assert created == []
