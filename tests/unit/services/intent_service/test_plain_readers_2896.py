"""Issue 2896: a reader that does not render Markdown gets each title as typed.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

A reply is stored with the escapes ``markdown_literal`` wrote, because the chat page
renders the stored turn. Every other reader of a stored reply or a stored question
takes them off with ``reminder_copy.plain_text`` (Arch, mail 01MAZWGE7AMCDXYRYT0ZBT3P1S).
This file pins the function, each reader that was changed, and a census of every read
of a stored reply or stored question under ``services/`` and ``web/``.
"""

from __future__ import annotations

import ast
import string
from collections import Counter
from pathlib import Path

import pytest

from services.intent_service import conversation_context, dropped_confirm
from services.intent_service.floor_write_ask import complete_confirm_question
from services.intent_service.reminder_copy import (
    MD_ESCAPED_CHARS,
    delete_confirm_question,
    markdown_literal,
    plain_text,
)
from services.intent_service.unwired_writes import _escape_echo

REPO_ROOT = Path(__file__).resolve().parents[4]

TITLES = [
    "*urgent* call",
    "see [notes](https://x.test)",
    "scratch_alpha *beta*",
    "#1 priority",
    "- groceries",
    "1. first",
    "2) second",
    "> quoted",
    "+ plus",
    "= equals",
    "a\\b",
    "back\\*slash",
    "`code` <b> & ~x~",
    "tick ` alone",
    "plain title",
]


# --- the function -----------------------------------------------------------------


@pytest.mark.parametrize("title", TITLES)
def test_plain_text_gives_back_the_title_as_typed(title):
    assert plain_text(markdown_literal(title)) == title


def test_plain_text_gives_back_every_character_the_escape_touches():
    for ch in MD_ESCAPED_CHARS:
        for title in (f"a{ch}b", f"{ch}lead", f"1{ch} x"):
            assert plain_text(markdown_literal(title)) == title, title


def test_the_round_trip_joins_whitespace_as_the_escape_does():
    assert plain_text(markdown_literal("two   spaces\nand a line")) == "two spaces and a line"


@pytest.mark.parametrize(
    "reply",
    [
        "I've added that. **Done.**",
        "Here they are:\n\n- one\n- two\n\n1. first\n2) second",
        "See [the guide](https://x.test) for more.",
        "Plain words, a dash - and a star * alone.",
        "",
    ],
)
def test_a_reply_with_no_escape_comes_back_the_same(reply):
    assert plain_text(reply) == reply


def test_code_is_left_alone():
    """A backslash inside code is text, in Markdown and here: a saved reply that holds
    a regular expression or a path must not change."""
    reply = (
        'Delete "\\*urgent\\*"?\n\n'
        "Use `grep '\\.py$'` or ``a\\*b`` here:\n\n"
        "```\nsed s/\\./x/ C:\\_dir\n```\n\n"
        "~~~python\nre.compile(r'\\[x\\]')\n~~~\n\n"
        "and \\_after\\_."
    )
    assert plain_text(reply) == (
        'Delete "*urgent*"?\n\n'
        "Use `grep '\\.py$'` or ``a\\*b`` here:\n\n"
        "```\nsed s/\\./x/ C:\\_dir\n```\n\n"
        "~~~python\nre.compile(r'\\[x\\]')\n~~~\n\n"
        "and _after_."
    )


def test_plain_text_also_undoes_the_echo_escaper():
    """``unwired_writes._escape_echo`` escapes a wider set (every ASCII punctuation
    character, and entities for ``&``, ``<``, ``>``). One inverse covers both."""
    heard = "archive <b>my</b> *old* repo & 'docs' (v1.2)! [x](y) #1"
    assert plain_text(_escape_echo(heard)) == heard
    for ch in string.punctuation:
        assert plain_text(_escape_echo(f"a{ch}b")) == f"a{ch}b", ch


def test_code_written_replies_hold_no_backslash_before_punctuation():
    """Arch's premise, pinned for the reply constants this issue's readers meet: the
    fixed questions hold no backslash escape of their own, so ``plain_text`` changes
    only what ``markdown_literal`` (or the echo escaper) wrote."""
    for question in (
        complete_confirm_question("call mom"),
        delete_confirm_question("call mom", "todo"),
        delete_confirm_question("call mom", "reminder"),
    ):
        assert "\\" not in question
        assert plain_text(question) == question


# --- the readers ------------------------------------------------------------------


def test_the_shared_history_hands_a_prompt_the_title_as_typed():
    session = "plain-readers-2896"
    user = "22222222-2222-2222-2222-222222222896"
    conversation_context.clear_context(session, user_id=user)
    ctx = conversation_context.get_or_create_context(session, user_id=user)
    turn = ctx.add_turn(message="delete the urgent one")
    stored = f'Delete "{markdown_literal("*urgent* scratch_alpha")}"? (yes/no)'
    turn.response = stored
    try:
        history = conversation_context.build_recent_history(session, user)
        assert history[-1] == {
            "role": "assistant",
            "content": 'Delete "*urgent* scratch_alpha"? (yes/no)',
        }
        # The stored turn is untouched: the page still renders it with its escapes.
        assert turn.response == stored
    finally:
        conversation_context.clear_context(session, user_id=user)


def test_a_dropped_confirm_recovers_the_title_as_typed_and_escapes_it_once():
    """The title is sliced out of the stored question. Whether the question's builder
    escapes it (the complete confirm does, since issue 2894) or not (the delete confirm,
    a template, does not yet), the note holds the title as typed and its line escapes it
    once.

    Issue 2894 changed this test: it was parametrised over handing each builder a raw
    or an already-escaped title, to stand in for a builder that escapes. The complete
    builder now escapes for itself, so the stand-in would escape twice; the test hands
    both builders the raw title and reads what each really stores."""
    title = "*urgent* call"
    complete_ask = complete_confirm_question(title)
    delete_ask = delete_confirm_question(title, "todo")
    assert markdown_literal(title) in complete_ask
    for ask, verb in ((complete_ask, "marked"), (delete_ask, "deleted")):
        note = dropped_confirm.note_from_ask(ask)
        assert note is not None and note.titles == (title,)
        assert f'"{markdown_literal(title)}"' in str(note) and verb in str(note)
        assert "\\\\" not in str(note)


def test_the_slack_converter_also_undoes_the_echo_escaper():
    """Before this issue the converter knew only ``markdown_literal``'s characters, so
    the echo line ("What I heard was: …") reached Slack with a backslash before each
    other punctuation mark. The entities for ``&``, ``<`` and ``>`` are Slack's own."""
    from services.integrations.slack.mrkdwn import markdown_to_mrkdwn

    heard = "archive my old repo (v1.2)! it's #1: 50% done"
    assert markdown_to_mrkdwn(_escape_echo(heard)) == heard
    assert markdown_to_mrkdwn(_escape_echo("a < b & c")) == "a &lt; b &amp; c"


def _calls_in(path: str, attr_or_name: str) -> list[ast.Call]:
    tree = ast.parse((REPO_ROOT / path).read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = (
                f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            )
            if name == attr_or_name:
                out.append(node)
    return out


def test_every_slash_command_reply_goes_through_the_slack_converter():
    """One seam for Slack text. Each ``"text"`` of a slash-command response that carries
    a handler's message is ``markdown_to_mrkdwn(message)``."""
    path = "services/integrations/slack/webhook_router.py"
    tree = ast.parse((REPO_ROOT / path).read_text(encoding="utf-8"))
    raw, converted = 0, 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) and key.value == "text":
                if isinstance(value, ast.Name) and value.id == "message":
                    raw += 1
                if (
                    isinstance(value, ast.Call)
                    and isinstance(value.func, ast.Name)
                    and value.func.id == "markdown_to_mrkdwn"
                ):
                    converted += 1
    assert raw == 0
    assert converted == 3


@pytest.mark.parametrize(
    "path, at_least",
    [
        ("services/intent_service/conversation_context.py", 1),
        ("services/intent_service/snapshot_assembly.py", 1),
        ("services/intent_service/dropped_confirm.py", 1),
        # 1 since issue 2819: the second reader was handle_reference_in_conversation,
        # deleted with its route.
        ("services/intent_service/document_handlers.py", 1),
        ("web/api/routes/artifacts.py", 1),
    ],
)
def test_each_changed_reader_calls_plain_text(path, at_least):
    assert len(_calls_in(path, "plain_text")) >= at_least


def test_a_saved_reply_is_stored_as_plain_text():
    """The save route strips before it stores: the argument of ``Artifact(content=...)``
    is the variable ``plain_text`` was assigned to."""
    source = (REPO_ROOT / "web/api/routes/artifacts.py").read_text(encoding="utf-8")
    assert 'content = plain_text((body.content or "").strip())' in source
    assert "content=content," in source


# --- the census -------------------------------------------------------------------

_RENDERED = "handed back into a reply or re-armed as the same ask; the page renders it"
_THREADED = "passed to the acceptance check, which tests only that an ask was stored"
_STORAGE = "storage mapping between the row and the domain object; no reader of the text"

#: Every file under services/ and web/ that reads a stored assistant reply
#: (``.assistant_response``, or ``.response`` of a conversation turn) and how many
#: times, with what the reads do. A new read fails this test until it says which form
#: it wants: ``plain_text`` or a row here with its reason.
STORED_REPLY_READS = {
    "services/intent_service/conversation_context.py": (
        5,
        "the history builder strips with plain_text; the others test for presence or "
        "rehydrate the stored turn as stored",
    ),
    "services/database/repositories.py": (
        3,
        "saves the turn, and builds the turns API's detail, whose one client is the chat "
        "page, which renders it",
    ),
    "services/database/models.py": (2, _STORAGE),
    "services/domain/models.py": (1, _STORAGE),
    "web/api/routes/conversations.py": (
        1,
        "the turns API: raw JSON to the chat page, which renders it",
    ),
    "services/conversation/reference_resolver.py": (
        3,
        "not wired: resolve_references_in_message has no live caller; if it is wired, "
        "its regexes over replies must read plain_text",
    ),
    "services/memory/conversation_summarizer.py": (
        2,
        "not wired: the session hooks have no caller; signal-word matching only",
    ),
}

#: Every file that reads a stored question (``.get("question")`` or ``["question"]``).
STORED_QUESTION_READS = {
    "services/intent_service/snapshot_assembly.py": (2, "the router's prompt: plain_text"),
    "services/intent_service/dropped_confirm.py": (
        2,
        "note_from_ask slices the title out and strips it; conversation_noun reads only "
        "the noun word",
    ),
    "services/intent/intent_service.py": (6, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/add_project_clarify.py": (6, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/link_repo_ask.py": (6, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/repo_clarification.py": (4, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/project_todos_read.py": (3, _RENDERED),
    "services/intent_service/delete_todo_pick.py": (2, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/drafted_issue.py": (2, _THREADED),
    "services/intent_service/grouped_confirm_ordinal.py": (2, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/overdue_copy_complete.py": (2, f"{_THREADED}; or {_RENDERED}"),
    "services/intent_service/project_archive_pick.py": (2, _RENDERED),
    "services/intent_service/todo_handlers.py": (2, _THREADED),
    "services/intent_service/todo_project_attach.py": (2, _RENDERED),
    "services/intent_service/canonical_handlers.py": (1, _RENDERED),
    "services/intent_service/orchestrator.py": (
        1,
        "the question the composed reply asks last, matched against the same turn's own "
        "rendered text",
    ),
    "services/intent_service/overdue_line_offer.py": (1, _THREADED),
    "services/intent_service/released_question.py": (1, _RENDERED),
    "services/intent_service/reminder_clear.py": (1, _THREADED),
    "services/intent_service/standup_todo_offer.py": (1, _RENDERED),
    "services/intent_service/todo_line_pick.py": (1, _THREADED),
    "services/intent_service/workflow_entries.py": (1, _RENDERED),
}

_TURN_NAMES = ("turn", "t", "last_turn", "prev", "prior")


def _census() -> tuple[Counter, Counter]:
    replies: Counter = Counter()
    questions: Counter = Counter()
    for root in ("services", "web"):
        for path in sorted((REPO_ROOT / root).rglob("*.py")):
            rel = path.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
                    if node.attr == "assistant_response":
                        replies[rel] += 1
                    elif (
                        node.attr == "response"
                        and isinstance(node.value, ast.Name)
                        and node.value.id in _TURN_NAMES
                        and rel.endswith("conversation_context.py")
                    ):
                        replies[rel] += 1
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "get"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value == "question"
                ):
                    questions[rel] += 1
                if (
                    isinstance(node, ast.Subscript)
                    and isinstance(node.ctx, ast.Load)
                    and isinstance(node.slice, ast.Constant)
                    and node.slice.value == "question"
                ):
                    questions[rel] += 1
    return replies, questions


def test_every_read_of_a_stored_reply_or_question_is_accounted_for():
    """The reader census (Arch): a new read of a stored reply or a stored question, in
    any file under ``services/`` or ``web/``, fails here until it is given a row."""
    replies, questions = _census()
    assert dict(replies) == {k: n for k, (n, _why) in STORED_REPLY_READS.items()}
    assert dict(questions) == {k: n for k, (n, _why) in STORED_QUESTION_READS.items()}
    for table in (STORED_REPLY_READS, STORED_QUESTION_READS):
        assert all(len(why) > 20 for _n, why in table.values())
