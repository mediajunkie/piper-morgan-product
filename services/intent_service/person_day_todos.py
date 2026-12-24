"""Issue 2794: the person's day rides with their rows.

A to-do list line shows its due date in the person's own day, and rows are one line
only when the title and that shown date match. Dozens of turns group or word lines
(the list, every pick, every confirm), most of them in sync code with no user id. So
the day is resolved at the ONE thing they all do first: load the person's to-dos
through the intent layer's service object.

:class:`PersonDayTodoService` wraps the real ``TodoManagementService``. Its
``list_todos`` sets this turn's ``(today, zone)`` when it is unset, then delegates
untouched; it never changes a row, and a second load in the same turn does not read
the zone again. Everything else is the real service's. The holder is reset at the top
of the turn (``resets_turn_day`` on ``IntentService.process_intent``).

A load inside a separate task (``asyncio.create_task``, ``asyncio.gather``) does NOT set
the turn's day: a task gets a copy of the context, so what it sets never reaches the
turn. The census in ``tests/test_architecture_enforcement.py`` cannot see that. A new
parallel read of to-dos must load once in the turn itself first (Arch, 01MAN3DXPBX).

Arch's ruling and conditions: mails 01MAMRQ2AT and 01MAMSH1CX, 2026-12-24.
"""

from typing import Any

import structlog

logger = structlog.get_logger(__name__)


async def ensure_turn_day(user_id: Any) -> None:
    """Set this turn's ``(today, zone)`` for ``user_id`` unless it is already set.
    The zone read degrades to UTC inside ``_resolve_user_today``; a failure here is
    logged by type and the turn goes on with the holder unset (UTC, with the
    reader's own warning)."""
    from services.consciousness.todo_consciousness import set_turn_day, turn_day_is_set

    if turn_day_is_set() or user_id is None:
        return
    try:
        from services.intent_service.context_assembler import _resolve_user_today

        today, zone = await _resolve_user_today(user_id)
        set_turn_day(today, zone)
    except Exception as e:  # silent-ok: logged; the list still renders, on UTC's day
        logger.warning("person_day_resolve_failed", error_type=type(e).__name__)


class PersonDayTodoService:
    """The intent layer's to-do service: the real one, plus the person's day set on
    the first ``list_todos`` of a turn."""

    def __init__(self, inner: Any):
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    async def list_todos(self, *args: Any, **kwargs: Any) -> Any:
        await ensure_turn_day(kwargs.get("user_id", args[0] if args else None))
        return await self._inner.list_todos(*args, **kwargs)
