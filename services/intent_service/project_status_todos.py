"""#2301 (handler-only): a status ask that names one of the person's projects also
shows that project's open todos.

Arch 2026-11-20 (mails 01M7Y2ZP7C, 01M7Y3JVMS), after two catalog wordings for a
``list_project_todos`` line failed their rule-7 screens: no catalog text changes.
Main's router already sends ``get_project_status`` with a ``project`` arg for
"what's in my Mobile Redesign project?" and "what's left to do in Mobile
Redesign", so the read hangs off that op:

1. The project is the router's arg, through the one reader
   (``todo_project_attach.router_project_name``, the word-set guard), then
   ``lookup``. Nothing reads a project name out of the person's words. No arg:
   today's reply, nothing added.
2. Only EXACTLY ONE match adds anything. Several, none, no projects, or a failed
   project read: today's reply, nothing added and no question (a status read asks
   nothing new). A failed project read is logged under its own event.
3. The block is code's, never the floor's: the floor does not receive the list.
   It is resolved before the floor is called and, when it is non-empty, the
   person's todo keys are taken out of the floor's context (Arch 11-22,
   01M8270WE5: the floor then has no todo to guess at). It goes after the
   floor's reply, under CXO's header, in the main list's own
   render (grouping, chips, numbering, cap line), and its lines are recorded as
   the last numbered list, so "complete the first one" binds to what was shown.
   A failed todo read says CXO's line; a partial list is never shown.
4. It goes on every status ask that names a project ("how is X going?" too):
   code cannot tell the phrasings apart, and a word check would be the parsing
   ADR-080 forbids.
5. The #2197 milestone branch comes first; when it resolves, nothing is added.

CXO 2026-11-20 (mails 01M7Y2W1YE, 01M7Y3EYRS): the three lines below. The header
names the STORED project, so "Launch project" typed against a stored "Launch"
shows what was matched.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, TypeVar

import structlog
from sqlalchemy.exc import SQLAlchemyError

from services.intent_service import todo_project_attach as _attach

logger = structlog.get_logger(__name__)

STATUS_OP = "get_project_status"

_V = TypeVar("_V")

OPEN_TODOS_HEADER = "Open to-dos in {project}:"
# CXO may drop this once today's status reply has been quoted (01M7Y3EYRS).
NO_OPEN_TODOS_LINE = "No open to-dos in it."
TODOS_READ_FAILED_LINE = "I couldn't check its to-dos just now."
CAP_LINE = "Showing the first {count} to-dos in {project}."


#: What the floor is given about the person's todos on a status turn (the STATUS
#: gather's keys, ``context_assembler.py``). When the block follows the floor's reply,
#: these are taken out of the floor's context, so the floor has no todo to name (Arch
#: 11-22, 01M8270WE5; the two ``*_source_failed`` keys go too, or the floor would say it
#: could not check todos above a list that shows them). Due reminders stay (CXO 11-22).
FLOOR_TODO_KEYS = (
    "pending_todos",
    "completed_todos",
    "pending_todo_count",
    "pending_todos_in_reminders",
    "pending_todos_source_failed",
    "completed_todos_source_failed",
)


def without_todo_keys(context: Dict[str, _V]) -> Dict[str, _V]:
    """A copy of a floor context (or its provenance map) with the todo keys REMOVED.

    Removed, never emptied: an empty ``pending_todos`` reads to the floor as a verified
    "zero pending items" (#1544), which would contradict the block. A missing key means
    "not gathered", and the floor says nothing about todos."""
    return {key: value for key, value in context.items() if key not in FLOOR_TODO_KEYS}


@dataclass(frozen=True)
class StatusTodos:
    """What ``status_todos_for_project`` found: the block (``""`` when nothing is added)
    and, when a block is shown, the STORED name of the one project it is about (the
    name its header shows). Issue 2415's all-code reply needs the name; the block's
    callers need only ``block``."""

    block: str = ""
    project: Optional[str] = None
    #: Issue 2467: the one project's id, so the all-code reply can ask ``has_repo``
    #: about it. Read only on that reply, never on a turn the floor answers.
    project_id: Optional[str] = None


async def status_todos_block(
    intent: Any, session_id: Optional[str], user_id: Optional[str], todo_handlers: Any
) -> str:
    """The text to put after the floor's status reply, or "" when nothing is
    added (``status_todos_for_project`` without the project name)."""
    return (await status_todos_for_project(intent, session_id, user_id, todo_handlers)).block


async def status_todos_for_project(
    intent: Any, session_id: Optional[str], user_id: Optional[str], todo_handlers: Any
) -> StatusTodos:
    """The block with the stored project name. It never raises (Arch 11-20,
    01M7Y4QVSY): this read was added on top of a reply the floor has already given,
    so no error in it may take that reply away. Any error is logged with its stack,
    and what the person is told is true."""
    if getattr(intent, "action", None) != STATUS_OP:
        return StatusTodos()
    from services.intent_service.chat_helpers import _coerce_todo_principal

    todo_user = _coerce_todo_principal(user_id)
    if not todo_user:
        return StatusTodos()
    try:
        resolution = await _attach.resolve(intent, todo_user)
    except (SQLAlchemyError, OSError) as e:
        logger.error("project_status_todos_project_read_failed", error=str(e))
        return StatusTodos()
    except (
        Exception
    ):  # silent-ok: Arch 11-20 (01M7Y4QVSY); stack logged, nothing added, the status reply stands
        logger.exception("project_status_todos_project_read_failed")
        return StatusTodos()
    if resolution is None or resolution.one is None:
        logger.info(
            "project_status_todos_not_one_project",
            named=resolution is not None,
            matches=len(resolution.matches) if resolution is not None else 0,
        )
        return StatusTodos()
    project = resolution.one
    name = str(getattr(project, "name", "") or "") or None
    try:
        block = str(await todo_handlers.project_status_todos(session_id, todo_user, project))
    except (SQLAlchemyError, OSError) as e:
        logger.error("project_status_todos_todo_read_failed", error=str(e))
        block = TODOS_READ_FAILED_LINE
    except (
        Exception
    ):  # silent-ok: Arch 11-20 (01M7Y4QVSY); stack logged, CXO's couldn't-check line is said
        logger.exception("project_status_todos_todo_read_failed")
        block = TODOS_READ_FAILED_LINE
    if not block:
        return StatusTodos()
    project_id = getattr(project, "id", None)
    return StatusTodos(
        block=block, project=name, project_id=str(project_id) if project_id else None
    )


async def has_repo(project_id: Optional[str]) -> Optional[bool]:
    """Whether a GitHub repo is linked to this project, or None when that could not be
    read. OWNER-SCOPED BY ITS ID: the only caller passes ``StatusTodos.project_id``,
    which ``status_todos_for_project`` took from ``todo_project_attach.resolve``, and
    that resolves only among the asking person's own active projects (Arch, 12-04).
    Issue 2467: the all-code status reply must not tell the person that connecting
    GitHub would give status for a project with no repo on it. It never raises, for the
    reason ``status_todos_for_project`` does not."""
    if not project_id:
        return None
    try:
        from services.database.repositories import RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            return bool(await RepositoryRepository(session).list_by_project(str(project_id)))
    except (SQLAlchemyError, OSError) as e:
        logger.error("project_status_todos_repo_read_failed", error=str(e))
        return None
    except (
        Exception
    ):  # silent-ok: issue 2467; stack logged, the reply falls back to the GitHub line it had
        logger.exception("project_status_todos_repo_read_failed")
        return None
