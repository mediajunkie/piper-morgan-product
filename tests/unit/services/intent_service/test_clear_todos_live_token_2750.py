"""Issue 2750: ``clear_todos`` goes live by its own token and by nothing else.

It is a READ resolver entry (it writes nothing itself), so the write allowlist does
not hold it back; what does is the live set. PPM's acceptance row (mail
01MAFYWBD2PX96NSJ8H4YBMBC2): it resolves to the clear flow only when its own token is
live, not with ``COMPLETE_TODO``/``DELETE_TODO`` or ``EXECUTION`` alone; and each
operation it resolves to still has to be live itself before the resolver re-enters it.

Layer: the registry, ``resolve_live_match`` and the resolver's own liveness check.
No chat turn and no model.
"""

import pytest

from services.intent_service import clear_todos, workflow_entries
from services.intent_service.inversion_live import (
    LIVE_CATEGORIES_ENV,
    _category_by_operation,
    registry_category_for,
    resolve_live_match,
)
from services.intent_service.inversion_router import derive_routing_grammar
from services.intent_service.workflow_dispatcher import (
    EffectClass,
    flip_write_allowed,
    get_action_workflows,
)


@pytest.fixture
def entry():
    workflow_entries.register_default_workflows()
    return get_action_workflows()["clear_todos"]


def _match(entry, cats):
    grammar = derive_routing_grammar()
    return resolve_live_match(
        operation="clear_todos",
        canonical=grammar.alias_to_canonical.get("clear_todos", "clear_todos"),
        flip_group=entry.flip_group,
        category=_category_by_operation(grammar).get("clear_todos"),
        cats=frozenset(cats),
    )


def test_the_entry_is_a_read_resolver_with_no_group_and_no_category(entry):
    assert entry.effect == EffectClass.READ
    assert entry.flip_group is None  # a read wave can never sweep it in
    assert registry_category_for("clear_todos") is None
    assert flip_write_allowed(entry) is True  # the write allowlist is not its gate


@pytest.mark.parametrize(
    "cats",
    [
        {"EXECUTION"},
        {"COMPLETE_TODO", "DELETE_TODO"},
        {"COMPLETE_TODO", "DELETE_TODO", "CREATE_TODO", "EXECUTION", "READ_STATUS"},
    ],
)
def test_it_is_not_live_without_its_own_token(entry, cats):
    assert _match(entry, cats) is None


def test_it_is_live_by_its_own_token(entry):
    assert _match(entry, {"CLEAR_TODOS"}) == "operation"


@pytest.mark.parametrize(
    "live_set,complete,delete",
    [
        ("clear_todos", False, False),  # its own token makes neither resolved op live
        ("clear_todos,complete_todo", True, False),
        ("clear_todos,delete_todo", False, True),
        ("clear_todos,complete_todo,delete_todo", True, True),
    ],
)
def test_each_resolved_operation_must_itself_be_live(
    monkeypatch, entry, live_set, complete, delete
):
    """The resolver is never a back door: it re-enters an operation only when that
    operation is live in its own right."""
    monkeypatch.setenv(LIVE_CATEGORIES_ENV, live_set)

    assert clear_todos._op_is_live_eligible("complete_todo") is complete
    assert clear_todos._op_is_live_eligible("delete_todo") is delete
