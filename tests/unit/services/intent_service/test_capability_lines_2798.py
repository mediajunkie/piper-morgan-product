"""Issue 2798: "What can you do?" says what a person can do with their to-dos and
reminders, first; the example asks follow; the two general lines come last; no
connect ask; nothing the model writes is shown. Words and order: CXO 2026-12-24
(01MAMNTCM7). Structure: Arch (01MAMP72FW).

Not changed here, and pinned as unchanged: the connection sentences below the list.
"is github connected?" routes to the same operation with no arguments (issue 2691),
so they stay until a topic argument can tell the two asks apart.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from services.intent_service.capability_answer import (
    render_capability_block,
    render_connection_lines,
)
from services.intent_service.capability_legibility import (
    capability_answer_lines_with_outwardness,
)
from services.intent_service.chat_pointers import (
    CAPABILITY_OPERATION_LINES,
    CORE_CAPABILITIES,
    capability_answer_lines,
)
from services.intent_service.conversational_floor import ConversationalFloor, FloorContext

TODO_LINE = (
    "With your to-dos you can add one, see your list, mark one done, delete one, "
    "or clear several at once."
)
REMINDER_LINE = "With reminders you can set one, see what's coming, or delete one."

GITHUB_NEEDS_RECONNECT = [
    {"name": "github", "status": "needs_reconnecting"},
    {"name": "calendar", "status": "inactive"},
]
NONE_CONNECTED = [{"name": n, "status": "inactive"} for n in ("github", "calendar")]


def _ctx(integrations):
    return {
        "capabilities": capability_answer_lines_with_outwardness(),
        "integrations": integrations,
    }


async def _serve(model_text, domain_context):
    llm = MagicMock()
    llm.complete = AsyncMock(return_value=model_text)
    floor = ConversationalFloor(llm_client=llm, system_prompt_base="You are Piper.")
    ctx = FloorContext(
        user_message="What can you do?",
        session_id="s",
        user_id=None,
        intent_category="DISCOVERY",
        intent_action="get_capabilities",
        intent_confidence=0.99,
        domain_context=domain_context,
    )
    return (await floor.respond(ctx)).message


class TestTheWords:
    def test_cxos_two_lines_exactly(self):
        assert [row.line for row in CAPABILITY_OPERATION_LINES] == [TODO_LINE, REMINDER_LINE]

    def test_the_to_do_line_claims_the_four_writes_and_the_read(self):
        ops = {op for op, _ in CAPABILITY_OPERATION_LINES[0].ops}
        assert ops == {
            "create_todo",
            "list_todos_query",
            "complete_todo",
            "delete_todo",
            "clear_todos",
        }

    def test_the_reminder_lines_delete_is_evidenced_by_a_reminder_worded_row(self):
        assert ("delete_todo", "reminder") in CAPABILITY_OPERATION_LINES[1].ops


class TestTheOrder:
    @pytest.mark.parametrize(
        "lines", [capability_answer_lines(), capability_answer_lines_with_outwardness()]
    )
    def test_lead_lines_first_asks_between_general_lines_last(self, lines):
        assert lines[:2] == [TODO_LINE, REMINDER_LINE]
        assert lines[-len(CORE_CAPABILITIES) :] == list(CORE_CAPABILITIES)
        middle = lines[2 : -len(CORE_CAPABILITIES)]
        assert middle and all(line.startswith('you can ask me: "') for line in middle)

    def test_the_quoted_to_do_and_reminder_asks_stay(self):
        lines = capability_answer_lines()
        assert 'you can ask me: "show me my todos"' in lines
        assert 'you can ask me: "what reminders do I have?"' in lines

    def test_the_whole_list_today(self):
        """CXO: nothing past about ten lines; 11 with both quoted asks kept, accepted."""
        assert capability_answer_lines() == [
            TODO_LINE,
            REMINDER_LINE,
            'you can ask me: "give me my standup"',
            'you can ask me: "what have you learned about my work style?"',
            'you can ask me: "what time is it?"',
            'you can ask me: "add a repo to my portfolio"',
            'you can ask me: "show me my todos"',
            'you can ask me: "list my projects"',
            'you can ask me: "what reminders do I have?"',
            "conversational PM guidance",
            "strategic thinking and prioritization frameworks",
        ]


class TestTheServedReply:
    @pytest.mark.asyncio
    async def test_the_reply_opens_with_the_head_and_the_to_do_line(self):
        msg = await _serve("NONE", _ctx(NONE_CONNECTED))
        assert msg.startswith(f"What I can do today:\n- {TODO_LINE}\n- {REMINDER_LINE}\n")

    @pytest.mark.asyncio
    async def test_the_models_own_to_do_sentence_is_not_shown(self):
        """Web's served turn, 12-23: the model's opener named the to-do verbs and the
        code block below did not. Now code names them and the model's text is gone."""
        said = "With todos, you can ask me to add new ones, show your list, and mark them done."
        msg = await _serve(said, _ctx(NONE_CONNECTED))
        assert said not in msg and "ask me to add new ones" not in msg
        assert msg == render_capability_block(_ctx(NONE_CONNECTED))

    @pytest.mark.asyncio
    async def test_no_connect_ask_in_the_list(self):
        msg = await _serve("NONE", _ctx(NONE_CONNECTED))
        head = msg.split("\n\n")[0]
        assert "connect my" not in head and "link my google calendar" not in head


class TestConnectionSentencesUnchanged:
    """Issue 2691: "is github connected?" is this same turn, and its answer is the
    connection sentence below the list. It must still be there."""

    @pytest.mark.asyncio
    async def test_needs_reconnecting_is_still_said_below_the_list(self):
        dc = _ctx(GITHUB_NEEDS_RECONNECT)
        msg = await _serve("NONE", dc)
        tail = "\n".join(render_connection_lines(dc))
        assert tail and msg.endswith(tail)
        assert "GitHub needs reconnecting" in msg

    @pytest.mark.asyncio
    async def test_nothing_connected_is_still_said_below_the_list(self):
        dc = _ctx(NONE_CONNECTED)
        msg = await _serve("NONE", dc)
        assert msg.endswith("\n".join(render_connection_lines(dc)))
