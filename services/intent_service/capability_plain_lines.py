"""The wired chat operations in the router grammar's own words (issue 2476).

One job: give the floor's capability list the SAME description of each wired operation
that the router's catalog shows, so the two models cannot be told different things about
what an operation does (Arch, mails 01M8M2GPD3 and 01M8M37C22, 2026-11-29).

THE BOUNDARY (#1595, ``TestInversionShadowNoExecutionBoundary``). This module references
``inversion_router`` and is on that test's named allowlist for one reason: it reads
``derive_routing_grammar()``, the registry-derived catalog TEXT. It never calls
the router's routing function, never builds or sees a routing decision, makes no model call and
returns only strings. Nothing here can dispatch. The floor imports this module and so
never references the router itself.
"""

from typing import List, Tuple


def plain_capability_lines() -> Tuple[List[str], List[str]]:
    """The wired operations in the router grammar's own words, one line each, and the
    wired names the grammar has no operation for (which keep their bare name).

    Derived from the same two sources the dispatch and the router already use:
    ``wired_chat_actions()`` for which names, ``derive_routing_grammar()`` for what each
    one is called in plain words (the rail entry's description, or ``ACTION_DESCRIPTIONS``,
    with ``ACTION_EXAMPLES`` where present). No words are written here. A description that
    reads badly is fixed at the registry, where the router reads it too (Arch: one source
    for both models, corrected under the router screen).
    """
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_dispatcher import wired_chat_actions

    described = {op.name: op for op in derive_routing_grammar().operations}
    lines: List[str] = []
    bare: List[str] = []
    for name in wired_chat_actions():
        op = described.get(name)
        if op is None or not (op.description or "").strip():
            bare.append(name)
            lines.append(f"- {name}")
            continue
        line = f"- {op.description.strip()}"
        if op.example:
            line += f' (e.g. "{op.example}")'
        lines.append(line)
    return lines, bare
