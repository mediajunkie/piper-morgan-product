"""
Todo Management API Routes (Issue #357: SEC-RBAC Phase 1.3)

Provides todo CRUD endpoints with ownership validation:
- Create, read, update, delete todos
- Todo filtering by owner
- User-isolated todo access
"""

from datetime import datetime, timezone
from typing import List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, field_validator

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.domain import models as domain
from web.api.dependencies import get_todo_repository
from web.api.exceptions import (
    ROLE_NOT_RECOGNISED_LINE,
    SHARE_ROLES,
    share_target_account_id,
)

router = APIRouter(prefix="/api/v1/todos", tags=["todos"])
logger = structlog.get_logger(__name__)

# Issue 2432 (CXO, comment 7144095698): reworded, marked.
TODO_TITLE_NEEDED_LINE = "Give the todo a title first."
DUE_DATE_NOT_READABLE_LINE = "I couldn't read that due date. Use a date like 2026-12-01."


# Pydantic models for sharing operations
class ShareTodoRequest(BaseModel):
    """Request model for sharing a todo with a user (SEC-RBAC Phase 2)"""

    user_id: str
    role: str = "viewer"  # Default to viewer (read-only) - can be viewer, editor, admin

    # Issue 2632: an account id is a UUID; anything else is refused before it is stored.
    _user_id_is_an_account_id = field_validator("user_id")(share_target_account_id)


class TodoSharePermissionResponse(BaseModel):
    """Response model for individual todo share permissions"""

    user_id: str
    role: str


class ShareTodoResponse(BaseModel):
    """Response model for sharing operations (SEC-RBAC Phase 2)"""

    id: str
    title: str
    owner_id: str
    shared_with: List[TodoSharePermissionResponse]
    message: str


class UpdateTodoRoleRequest(BaseModel):
    """Request model for updating a user's role on a todo (SEC-RBAC Phase 2)"""

    role: str  # viewer, editor, admin


class TodoUserRoleResponse(BaseModel):
    """Response model for user's role on a todo (SEC-RBAC Phase 2)"""

    role: str  # owner, admin, editor, viewer, or null
    message: str


class SharedTodosResponse(BaseModel):
    """Response model for shared todos"""

    todos: List[dict]
    count: int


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
            detail="Failed to create todo",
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
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo not found: {todo_id}",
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
            detail="Failed to retrieve todo",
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
            detail="Failed to retrieve todos",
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
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo not found: {todo_id}",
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
                detail="Failed to update todo",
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
            detail="Failed to update todo",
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
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo not found: {todo_id}",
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
            detail="Failed to delete todo",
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
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Todo not found: {todo_id}",
            )

        completed = await todo_repo.complete_todo(todo_id, owner_id=current_user.sub)

        if not completed:
            # The todo existed a moment ago but the update touched nothing —
            # report the failure honestly instead of claiming completion.
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to complete todo",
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
            detail="Failed to complete todo",
        )


@router.post("/{todo_id}/share")
async def share_todo(
    todo_id: str,
    request: ShareTodoRequest,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> ShareTodoResponse:
    """
    Share a todo with another user at specified role (owner only - SEC-RBAC Phase 2).

    Owner explicitly specifies role when sharing:
    - viewer: Read-only access
    - editor: Can modify content
    - admin: Can share with others (but not delete)

    Args:
        todo_id: ID of the todo to share
        request: ShareTodoRequest with user_id and role
        current_user: Current authenticated user (must be owner)
        todo_repo: Todo repository (injected)

    Returns:
        Updated todo with shared_with array of {user_id, role} objects

    Raises:
        HTTPException 400: Invalid user_id or role
        HTTPException 404: Todo not found or user not owner
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 2 Role-Based Permissions
    """
    try:
        if not request.user_id or not request.user_id.strip():
            # Issue 2432 (CXO): unmarked, so it answers the 400 status line.
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_id is required",
            )

        # Validate role
        valid_roles = SHARE_ROLES
        if request.role not in valid_roles:
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ROLE_NOT_RECOGNISED_LINE
            )

        # Convert string role to ShareRole enum
        share_role = domain.ShareRole(request.role)

        # Share todo (owner-only operation)
        shared_todo = await todo_repo.share_todo(
            todo_id, current_user.sub, request.user_id, share_role
        )

        if not shared_todo:
            logger.warning(
                "todo_share_unauthorized",
                user_id=current_user.sub,
                todo_id=todo_id,
                target_user=request.user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found or you don't have permission to share it",
            )

        logger.info(
            "todo_shared",
            owner_id=current_user.sub,
            todo_id=todo_id,
            shared_with_user=request.user_id,
            role=request.role,
        )

        # Convert shared_with SharePermission objects to response format
        shared_with_response = [
            TodoSharePermissionResponse(user_id=perm.user_id, role=perm.role.value)
            for perm in shared_todo.shared_with
        ]

        return ShareTodoResponse(
            id=shared_todo.id,
            title=shared_todo.title,
            owner_id=shared_todo.owner_id,
            shared_with=shared_with_response,
            message=f"Todo shared with user {request.user_id} as {request.role}",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_share_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to share todo",
        )


@router.delete("/{todo_id}/share/{user_id}")
async def unshare_todo(
    todo_id: str,
    user_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Remove sharing access from a todo (owner only - SEC-RBAC Phase 1.4).

    Revokes read access for the specified user.

    Args:
        todo_id: ID of the todo to unshare
        user_id: ID of user to remove from shared_with
        current_user: Current authenticated user (must be owner)
        todo_repo: Todo repository (injected)

    Returns:
        Success status

    Raises:
        HTTPException 404: Todo not found or user not owner
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.4 Shared Resource Access
    """
    try:
        # Unshare todo (owner-only operation)
        unshared_todo = await todo_repo.unshare_todo(todo_id, current_user.sub, user_id)

        if not unshared_todo:
            logger.warning(
                "todo_unshare_unauthorized",
                user_id=current_user.sub,
                todo_id=todo_id,
                unshare_from_user=user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found or you don't have permission to unshare it",
            )

        logger.info(
            "todo_unshared",
            owner_id=current_user.sub,
            todo_id=todo_id,
            unshared_from_user=user_id,
        )

        return {
            "success": True,
            "message": f"User {user_id} no longer has access to this todo",
            "todo_id": todo_id,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_unshare_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unshare todo",
        )


@router.put("/{todo_id}/share/{user_id}")
async def update_todo_share_role(
    todo_id: str,
    user_id: str,
    request: UpdateTodoRoleRequest,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> dict:
    """
    Update a user's role for a shared todo (owner only - SEC-RBAC Phase 2).

    Changes the role of an already-shared user (viewer, editor, admin).

    Args:
        todo_id: ID of the todo
        user_id: ID of user whose role to update
        request: UpdateTodoRoleRequest with new role
        current_user: Current authenticated user (must be owner)
        todo_repo: Todo repository (injected)

    Returns:
        Success status with updated role

    Raises:
        HTTPException 400: Invalid role
        HTTPException 404: Todo not found or user not owner or user not shared with
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 2 Role-Based Permissions
    """
    try:
        # Validate role
        valid_roles = SHARE_ROLES
        if request.role not in valid_roles:
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=ROLE_NOT_RECOGNISED_LINE
            )

        # Convert string role to ShareRole enum
        share_role = domain.ShareRole(request.role)

        # Update role
        success = await todo_repo.update_share_role(todo_id, current_user.sub, user_id, share_role)

        if not success:
            logger.warning(
                "todo_update_role_failed",
                user_id=current_user.sub,
                todo_id=todo_id,
                target_user=user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found, you don't have permission, or user is not shared with this todo",
            )

        logger.info(
            "todo_share_role_updated",
            owner_id=current_user.sub,
            todo_id=todo_id,
            target_user=user_id,
            new_role=request.role,
        )

        return {
            "success": True,
            "message": f"Updated user {user_id} role to {request.role}",
            "todo_id": todo_id,
            "user_id": user_id,
            "role": request.role,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_update_role_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update share role",
        )


@router.get("/{todo_id}/my-role")
async def get_todo_my_role(
    todo_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> TodoUserRoleResponse:
    """
    Get current user's role for a todo (SEC-RBAC Phase 2).

    Returns the role of the current user for the specified todo:
    - 'owner': User owns the todo
    - 'admin': User can share and modify
    - 'editor': User can modify content
    - 'viewer': User can read only
    - None: User has no access (404)

    Args:
        todo_id: ID of the todo
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        Current user's role for the todo

    Raises:
        HTTPException 404: Todo not found or user has no access
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 2 Role-Based Permissions
    """
    try:
        # Get user's role
        role = await todo_repo.get_user_role(todo_id, current_user.sub)

        if not role:
            logger.info(
                "todo_no_access",
                user_id=current_user.sub,
                todo_id=todo_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo not found or you don't have access to it",
            )

        logger.info(
            "todo_role_retrieved",
            user_id=current_user.sub,
            todo_id=todo_id,
            role=role,
        )

        return TodoUserRoleResponse(role=role, message=f"You have {role} access to this todo")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "todo_get_role_error",
            user_id=current_user.sub,
            todo_id=todo_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user role",
        )


@router.get("/shared-with-me")
async def get_shared_todos(
    current_user: JWTClaims = Depends(get_current_user),
    todo_repo=Depends(get_todo_repository),
) -> SharedTodosResponse:
    """
    Get todos shared with the current user (SEC-RBAC Phase 1.4).

    Returns all todos where the current user is in the shared_with array.
    Does not include todos owned by the current user (see GET / for owned todos).

    Args:
        current_user: Current authenticated user
        todo_repo: Todo repository (injected)

    Returns:
        List of todos shared with this user

    Raises:
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.4 Shared Resource Access
    """
    try:
        shared_todos = await todo_repo.get_todos_shared_with_me(current_user.sub)

        logger.info(
            "shared_todos_retrieved",
            user_id=current_user.sub,
            count=len(shared_todos),
        )

        return SharedTodosResponse(
            todos=[
                {
                    "id": t.id,
                    "title": t.title,
                    "description": t.description,
                    "owner_id": t.owner_id,
                    "status": t.status,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in shared_todos
            ],
            count=len(shared_todos),
        )

    except Exception as e:
        logger.error(
            "shared_todos_error",
            user_id=current_user.sub,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve shared todos",
        )
