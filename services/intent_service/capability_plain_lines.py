"""The wired chat operations in plain words, from the router grammar (issue 2476).

One job: give the floor's capability list a description of each wired operation from the
same registry the router's catalog is built from, so the two models are told about the
same set of operations (Arch, mails 01M8M2GPD3 and 01M8M37C22, 2026-11-29).

AMENDED 2026-12-23 (issue 2796 step 1, Arch 01MAJ46X1PVP8Q2QWKDSYP0D1M). The rule was
"the SAME description the router's catalog shows". It is now: one meaning per operation,
written twice where it has to be. ``description`` is what a person may be told and is
all this module reads. An entry may also carry ``router_description``, the router's own
line with routing rules and argument names; this module never reads it, because the
floor's words reach a person. Which operations are listed still comes from one registry
for both models; only the wording can differ.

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
