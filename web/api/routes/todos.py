"""
Todo Management API Routes (Issue #357: SEC-RBAC Phase 1.3)

Provides todo CRUD endpoints with ownership validation:
- Create, read, update, delete todos
- Todo filtering by owner
- User-isolated todo access
"""

from datetime import datetime, timezone
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.domain import models as domain
from web.api.dependencies import get_todo_repository

router = APIRouter(prefix="/api/v1/todos", tags=["todos"])
logger = structlog.get_logger(__name__)

# Issue 2432 (CXO, comment 7144095698): reworded, marked.
TODO_TITLE_NEEDED_LINE = "Give the to-do a title first."
DUE_DATE_NOT_READABLE_LINE = "I couldn't read that due date. Use a date like 2026-12-01."
# Issue 2837 (CXO, mail 01MAQ464WSM284Q1Z3671BKPMR): a toast showed the to-do's id.
TODO_NOT_FOUND_LINE = "I couldn't find that to-do."


class CreateTodoRequest(BaseModel):
    """Request model for creating a todo (Issue #468)"""

    title: str
    description: Optional[str] = None
    status: Optional[str] = "pending"
    priority: Optional[str] = "medium"
    # #1541: the /todos page has ALWAYS sent due_date from its create dialog;
    # this model had no such field, so Pydantic silently dropped it and
    # page-created due dates never persisted (which is also why they could
    # never surface in Slack /standup). ISO date or datetime string.
    due_date: Optional[str] = None


@router.post("")
async def create_todo(
    request: CreateTodoRequest,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Create a new todo with ownership validation (SEC-RBAC).

    Args:
        request: CreateTodoRequest with title and optional fields
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        Created todo with ID and metadata

    Raises:
        HTTPException 400: Invalid input
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    Issue #468: Accept JSON body instead of query params
    """
    try:
        if not request.title or not request.title.strip():
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=TODO_TITLE_NEEDED_LINE
            )

        # #1541: parse due_date (the page sends "YYYY-MM-DD" from
        # <input type="date">). Honest 400 on garbage, never a silent drop.
        due_date: Optional[datetime] = None
        if request.due_date:
            try:
                due_date = datetime.fromisoformat(request.due_date)
            except ValueError:
                raise UserFacingHTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=DUE_DATE_NOT_READABLE_LINE
                )
            if due_date.tzinfo is None:
                due_date = due_date.replace(tzinfo=timezone.utc)

        # Create todo with ownership
        # Note: Todo domain model uses 'text' not 'title' (title is a property)
        new_todo = domain.Todo(
            text=request.title,
            description=request.description or "",
            status=request.status or "pending",
            priority=request.priority or "medium",
            due_date=due_date,
            owner_id=current_user.sub,
        )

        created_todo = await todo_repo.create_todo(new_todo)

        logger.info(
            "todo_created",
            user_id=current_user.sub,
            todo_id=created_todo.id,
            title=request.title,
        )

        return {
            "id": created_todo.id,
            "title": created_todo.title,
            "description": created_todo.description,
            "status": created_todo.status,
            "priority": created_todo.priority,
            "owner_id": created_todo.owner_id,
            "due_date": created_todo.due_date.isoformat() if created_todo.due_date else None,
            "created_at": created_todo.created_at.isoformat() if created_todo.created_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_create_error",
            user_id=current_user.sub,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create to-do",
        )


@router.get("/{todo_id}")
async def get_todo(
    todo_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Get todo by ID with ownership validation (SEC-RBAC).

    Only returns todo if current user is the owner.

    Args:
        todo_id: Todo ID to retrieve
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        Todo metadata (if owned by current user)

    Raises:
        HTTPException 404: Todo not found or not owned by current user
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    """
    try:
        todo_obj = await todo_repo.get_todo_by_id(todo_id, owner_id=current_user.sub)

        if not todo_obj:
            # Issue 2837: the id goes to the log, never into the line a person reads.
            logger.info("todo_not_found", user_id=current_user.sub, todo_id=todo_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=TODO_NOT_FOUND_LINE,
            )

        logger.info(
            "todo_retrieved",
            user_id=current_user.sub,
            todo_id=todo_id,
        )

        return {
            "id": todo_obj.id,
            "title": todo_obj.title,
            "description": todo_obj.description,
            "status": todo_obj.status,
            "priority": todo_obj.priority,
            "owner_id": todo_obj.owner_id,
            "created_at": todo_obj.created_at.isoformat() if todo_obj.created_at else None,
            "updated_at": todo_obj.updated_at.isoformat() if todo_obj.updated_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_get_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve to-do",
        )


@router.get("")
async def list_todos(
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    List all todos owned by current user (SEC-RBAC).

    Returns:
        List of todos owned by current user

    Raises:
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    """
    try:
        todos = await todo_repo.get_todos_by_owner(current_user.sub)

        logger.info(
            "todos_retrieved",
            user_id=current_user.sub,
            count=len(todos),
        )

        return {
            "todos": [
                {
                    "id": t.id,
                    "text": t.title,  # Frontend expects 'text' field
                    "status": t.status,
                    "priority": t.priority,
                    "owner_id": t.owner_id,
                    # #1541: the template has always rendered todo.due_date;
                    # this payload never carried it, so that branch was dead.
                    "due_date": t.due_date.isoformat() if t.due_date else None,
                    # #1569: reminders ARE todos with reminder_date set
                    # (unified model) — but the create-reminder path also sets
                    # due_date to the same value, so due_date alone cannot
                    # distinguish a reminder from a due-dated todo. The page's
                    # reminder chip/grouping key off this field, never title
                    # text. (TodoDB.to_domain already carried it; only this
                    # serialization dropped it.)
                    "reminder_date": t.reminder_date.isoformat() if t.reminder_date else None,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    # MUX Lifecycle (#708) - include when present for UI indicator
                    "lifecycle_state": t.lifecycle_state.value if t.lifecycle_state else None,
                }
                for t in todos
            ],
            "count": len(todos),
        }

    except Exception as e:
        logger.error(
            "todos_get_error",
            user_id=current_user.sub,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve to-dos",
        )


@router.put("/{todo_id}")
async def update_todo(
    todo_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    # #1436 B5: renamed (public API preserved via alias) — a param literally
    # named `status` shadowed the starlette `status` module, so every
    # 404/400/500 branch in this function raised AttributeError instead of the
    # intended HTTPException.
    todo_status: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = None,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Update todo with ownership validation (SEC-RBAC).

    Only allows updating if current user is the owner.

    Args:
        todo_id: Todo ID to update
        title: New todo title (optional)
        description: New todo description (optional)
        todo_status: New todo status (optional; query param name stays `status`)
        priority: New todo priority (optional)
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        Updated todo

    Raises:
        HTTPException 404: Todo not found or not owned by current user
        HTTPException 400: Invalid input
        HTTPException 500: Server error (including a repo refusal — never a
            fake success)

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    Issue #1548: this route called ``update_todo(todo_obj)`` — an imagined
        signature. The real TodoRepository.update_todo is
        ``update_todo(todo_id, updates: Dict, owner_id, is_admin=False)``,
        so every PUT raised TypeError against the real repo and surfaced as
        a 500. The old tests never caught it because their mocks were
        hand-rolled to the imagined interface (the #1541 delete-lie pattern).
    """
    try:
        # Verify ownership
        todo_obj = await todo_repo.get_todo_by_id(todo_id, owner_id=current_user.sub)

        if not todo_obj:
            # Issue 2837: the id goes to the log, never into the line a person reads.
            logger.info("todo_not_found", user_id=current_user.sub, todo_id=todo_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=TODO_NOT_FOUND_LINE,
            )

        # Build the updates dict in the repository's field vocabulary.
        # The domain model stores the title in `text` (title is a property),
        # and the repository routes `text` to the parent ItemDB table —
        # sending "title" would raise "Unconsumed column names".
        updates = {}
        if title is not None:
            if not title.strip():
                raise UserFacingHTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=TODO_TITLE_NEEDED_LINE
                )
            updates["text"] = title

        if description is not None:
            updates["description"] = description

        if todo_status is not None:
            updates["status"] = todo_status

        if priority is not None:
            updates["priority"] = priority

        updated = await todo_repo.update_todo(todo_id, updates, owner_id=current_user.sub)

        if not updated:
            # The todo existed a moment ago but the update touched nothing —
            # report the failure honestly instead of claiming success.
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update to-do",
            )

        logger.info(
            "todo_updated",
            user_id=current_user.sub,
            todo_id=todo_id,
        )

        return {
            "id": updated.id,
            "title": updated.title,
            "status": updated.status,
            "priority": updated.priority,
            "owner_id": updated.owner_id,
            "updated_at": updated.updated_at.isoformat() if updated.updated_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_update_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update to-do",
        )


@router.delete("/{todo_id}")
async def delete_todo(
    todo_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Delete todo with ownership validation (SEC-RBAC).

    Only allows deleting if current user is the owner.

    Args:
        todo_id: Todo ID to delete
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        Success message

    Raises:
        HTTPException 404: Todo not found or not owned by current user
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    """
    try:
        # Verify ownership before deleting
        todo_obj = await todo_repo.get_todo_by_id(todo_id, owner_id=current_user.sub)

        if not todo_obj:
            # Issue 2837: the id goes to the log, never into the line a person reads.
            logger.info("todo_not_found", user_id=current_user.sub, todo_id=todo_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=TODO_NOT_FOUND_LINE,
            )

        await todo_repo.delete_todo(todo_id, owner_id=current_user.sub)

        logger.info(
            "todo_deleted",
            user_id=current_user.sub,
            todo_id=todo_id,
        )

        return {
            "status": "deleted",
            "todo_id": todo_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_delete_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete to-do",
        )


@router.post("/{todo_id}/complete")
async def complete_todo(
    todo_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Mark a todo completed, with ownership validation (SEC-RBAC).

    Issue #1541: the /todos page had NO completion control and the API had no
    completion route — Complete is the primary verb of a todo list. Mirrors
    the delete route's ownership pattern (verify via get_todo_by_id scoped to
    owner, then act) and calls TodoRepository.complete_todo, which sets
    status/completed/completed_at — the exact fields the Slack /standup
    "Yesterday" section reads.

    Args:
        todo_id: Todo ID to complete
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        The completed todo (status, completed, completed_at)

    Raises:
        HTTPException 404: Todo not found or not owned by current user
        HTTPException 500: Server error (including a repo refusal — never a
            fake success)
    """
    try:
        # Verify ownership before completing
        todo_obj = await todo_repo.get_todo_by_id(todo_id, owner_id=current_user.sub)

        if not todo_obj:
            # Issue 2837: the id goes to the log, never into the line a person reads.
            logger.info("todo_not_found", user_id=current_user.sub, todo_id=todo_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=TODO_NOT_FOUND_LINE,
            )

        completed = await todo_repo.complete_todo(todo_id, owner_id=current_user.sub)

        if not completed:
            # The todo existed a moment ago but the update touched nothing —
            # report the failure honestly instead of claiming completion.
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to complete to-do",
            )

        logger.info(
            "todo_completed",
            user_id=current_user.sub,
            todo_id=todo_id,
        )

        return {
            "id": completed.id,
            "title": completed.title,
            "status": completed.status,
            "completed": completed.completed,
            "completed_at": completed.completed_at.isoformat() if completed.completed_at else None,
            "owner_id": completed.owner_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_complete_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete to-do",
        )
