"""#2132 option (b), Arch condition 3: router-hidden rail entries are a ratchet, ceiling 4.

Ceiling 1 (compare_documents, 10-23); raised to 2 by Arch's ruling 2026-11-07 20:26 for
analyze_repository (#2270), and to 3 by his 2026-11-08 07:53 for
change_remembered_preference (#955), with the same named exit. He called 3 the last
raise: a fourth hidden entry needed #2149 to move, or the live-set route.

**Raised to 4 by Arch's own amendment of that cap, 2026-11-22 12:29 (mail 01M82F5PKR),
for list_project_todos (issue 2413).** His reasons: both named exits are closed for
this op. The live-set route was measured closed (two catalog wordings for this read
failed rule 7 on 11-20), and #2149 is open and unplaced. Holding the cap would have
left a served reply that names a list it never showed. Conditions: #2149 is the exit
(the entry turns visible behind a fresh rule-7 screen or retires, and the ceiling
comes down); a landing pin goes through ``router_none_stands`` with the two served
phrasings (``test_project_todos_read_2413.py``). At that ruling a fifth entry waited
on #2149 being decided.

**#2149 was decided on 2026-12-04: ADR-085**
(``docs/internal/architecture/adrs/adr-085-the-router-is-one-flat-catalog-with-a-bounded-hidden-tier.md``).
The paragraphs above are the history of the raises; ADR-085's five conditions are
the rule now. A ``router_visible=False`` entry is reachable only through the legacy
classifier. The router-hidden entries are a permanent, bounded tier, never a second
routing surface. An entry may be hidden only while all five conditions hold: its
effect (READ, or a WRITE outside the router's live set); a recorded reason it is
hidden; a landing pin through ``router_none_stands``; this ratchet; and a recorded
measurement of the classifier's own output on its served phrasings, re-run before
any change to the classifier's model or frozen prompt lands (issue 2505 holds the
first one). The ceiling moves only by an Arch ruling that cites those conditions;
it need not come down. A fifth entry needs such a ruling.

A hidden entry's legacy landing must survive EVERY legacy-side override:
``router_none_stands`` today (#2112; it sent compare to the floor on alpha
a54540c0a8 until 90f0000588), and any override added later. A new override
must exempt router-hidden landings, or the hidden entry closes nothing.
"""

from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows

# Arch 2026-11-07 20:26 (#2270): raised to 2 for analyze_repository, the same exit
# (#2149); its landing pin is test_analyze_repository_2270.py's router-none test.
# Arch 2026-11-08 07:53 (#955): raised to 3; landing pin in
# test_change_remembered_preference_955.py.
# Arch 2026-11-22 12:29 (issue 2413, mail 01M82F5PKR): raised to 4 by his amendment of
# his own cap. Landing pin in test_project_todos_read_2413.py.
# 2026-12-04, ADR-085: the ceiling moves only by an Arch ruling citing its conditions.
ROUTER_HIDDEN_CEILING = 4
EXPECTED_ROUTER_HIDDEN = {
    "compare_documents",
    "analyze_repository",
    "change_remembered_preference",
    "list_project_todos",
}


def test_router_hidden_entries_are_ratcheted():
    register_default_workflows()
    entries: dict = {}
    for k, e in get_action_workflows().items():
        entries.setdefault(id(e), (k, e))  # an entry is named by its first key
    hidden = {k for k, e in entries.values() if not e.router_visible}
    assert len(hidden) <= ROUTER_HIDDEN_CEILING, sorted(hidden)
    assert hidden == EXPECTED_ROUTER_HIDDEN


def test_the_classifier_example_teaches_compare_documents():
    from services.intent_service.prompts import INTENT_CLASSIFICATION_PROMPT

    assert (
        '"compare these two documents" → {{"category": "analysis", "action": "compare_documents"'
        in INTENT_CLASSIFICATION_PROMPT
    )
