"""#2236: the capability answer is rendered in code, not composed by the model.

ADR-080: the model decides meaning, code decides what's true. On the
IDENTITY/DISCOVERY floor path (``DISCOVERY/get_capabilities`` included) the
capability claims are the #1428 ledger lines, verbatim and in order
(``capability_answer_lines_with_outwardness()``, which the #1433 ratchet
verifies row by row), and the connection state is the canonical status read
(#1547, ``context["integrations"]``). Both are rendered here.

Issue 2798 (Arch and CXO, 2026-12-24): the reply on a capability turn is code
only. The model's text is discarded whole. Until then one guarded opening line
was kept (#950), and a sentence about what a person "can ask" passed the guard.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.intent_service.capability_legibility import settings_place

#: CXO's exact line (#2151 rule): a failed or untrustworthy status read states no
#: connection facts at all, and is never rendered as "not connected".
COULDNT_CHECK_LINE = "I couldn't check which tools you've connected just now."

#: The model is told this on a capability turn. Issue 2798: its reply is discarded
#: whatever it says, so the instruction only keeps the unused call short.
NO_OPENER_TOKEN = "NONE"

CAPABILITY_TURN_INSTRUCTION = (
    "[Capability turn: the answer to this message is written by the system from "
    f"verified records, and your reply is not shown. Reply with exactly {NO_OPENER_TOKEN}.]"
)

NONE_CONNECTED_LINE = (
    "None of your tools are connected yet, so I'm not reading from any of them. "
    "You can connect GitHub or Google Calendar in Settings → Integrations."
)


NOT_READING_ANY_LINE = "I'm not reading from any of your tools right now."


def needs_reconnecting_sentence(names: List[str]) -> str:
    """Issue 2418: the reconnect fact as one sentence to the person, with no cause
    (issue 2417). CXO's words, 2026-11-22 (01M831QSW9)."""
    if len(names) == 1:
        # CXO 01M832BJE4, Arch 01M8345420: the sub-path only where Settings has that
        # place, read from the one list in capability_legibility.
        return f"{names[0]} needs reconnecting. You can do that in {settings_place(names[0])}."
    listed = ", ".join(names[:-1]) + " and " + names[-1]
    return f"{listed} need reconnecting. You can do that in Settings → Integrations."


#: Issue 2415 (CXO 2026-11-23, 01M84S7E7T and 01M84WH42P): GitHub never connected, as
#: one fact and the one place to act. The place is GitHub's own row, the same pointer
#: the reconnect sentence gives, read from the one list (``settings_place``).
GITHUB_NOT_CONNECTED_SENTENCE = (
    f"GitHub isn't connected. You can connect it in {settings_place('GitHub')}."
)


def render_connection_lines(domain_context: Dict[str, Any]) -> List[str]:
    """Connection state from the canonical status service read, as code-rendered lines.

    A failed or missing read yields only CXO's couldn't-check line: no connection
    facts, never "not connected" as a default.
    """
    from services.integrations.integration_status_service import offered_connectors

    BETA_OFFERED_CONNECTORS = offered_connectors()  # #2238: this host's set, read at call time
    from services.intent_service.capability_legibility import (
        INTEGRATION_DISPLAY,
        chat_reads_line,
    )

    integrations = domain_context.get("integrations")
    if (
        domain_context.get("integrations_source_failed")
        or not isinstance(integrations, list)
        or not integrations
    ):
        return [COULDNT_CHECK_LINE]

    def _disp(name: object) -> str:
        return INTEGRATION_DISPLAY.get(str(name), str(name).title())

    def _keys(status: str) -> List[str]:
        return [
            str(i.get("name"))
            for i in integrations
            if isinstance(i, dict) and i.get("name") and i.get("status") == status
        ]

    connected = _keys("active")
    reconnect = [_disp(k) for k in _keys("needs_reconnecting")]
    absent = [BETA_OFFERED_CONNECTORS[k] for k in BETA_OFFERED_CONNECTORS if k in _keys("inactive")]

    lines: List[str] = []
    if connected:
        lines.append("Connected, and what I read from each:")
        lines.extend(f"- {_disp(key)}: {chat_reads_line(key)}" for key in connected)
    elif reconnect:
        # Issue 2418 (CXO 01M831QSW9): "none ... yet" and its offer to connect GitHub
        # are false for a person whose connection needs reconnecting.
        lines.append(NOT_READING_ANY_LINE)
    else:
        lines.append(NONE_CONNECTED_LINE)
    if reconnect:
        lines.append(needs_reconnecting_sentence(reconnect))
    if absent and (connected or reconnect):
        lines.append(
            "Not connected, so I'm not using them (connect in Settings → Integrations): "
            + ", ".join(absent)
        )
    return lines


def render_capability_block(domain_context: Dict[str, Any]) -> str:
    """The code-rendered capability answer: ledger lines verbatim, then connection state."""
    from services.intent_service.capability_legibility import (
        OUTWARDNESS_CONVENTION,
        describe_outwardness,
    )
    from services.shared_types import Outwardness

    caps = [str(c) for c in (domain_context.get("capabilities") or [])]
    parts: List[str] = []
    if caps:
        parts.append("What I can do today:\n" + "\n".join(f"- {c}" for c in caps))
        marker = describe_outwardness(Outwardness.OUTWARD)
        if marker and any(marker in c for c in caps):
            parts.append(OUTWARDNESS_CONVENTION)
    parts.append("\n".join(render_connection_lines(domain_context)))
    return "\n\n".join(parts)


#: The routed op whose answer is the capability list (Arch: "on the capability answer").
#: An IDENTITY turn (get_identity) keeps the floor's own answer, unchanged.
CAPABILITY_OPS = frozenset({"get_capabilities"})


def is_capability_turn(
    intent_action: Optional[str], domain_context: Optional[Dict[str, Any]]
) -> bool:
    """True when the router's verdict is a capability op AND the identity gatherer
    put the ledger lines on this floor turn. Keyed on the routed op, not on the
    context key alone."""
    caps = (domain_context or {}).get("capabilities")
    return intent_action in CAPABILITY_OPS and isinstance(caps, list) and bool(caps)


def compose_capability_reply(model_text: Optional[str], domain_context: Dict[str, Any]) -> str:
    """Issue 2798: the code-rendered block and nothing else. ``model_text`` is the
    floor model's reply on this turn; it is taken so the caller cannot keep it by
    accident, and it is never used."""
    del model_text
    return render_capability_block(domain_context)
