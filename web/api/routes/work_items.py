"""
Work Items API Routes (Issue #710: MUX-WORKITEMS-VIEW)

Closed 2026-12-09: both routes refuse (see the note above the routes).
"""

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims

router = APIRouter(prefix="/api/v1/work-items", tags=["work-items"])
logger = structlog.get_logger(__name__)


# CLOSED 2026-12-09 (HOST's ruling, fix 1; Arch concurs). The work_items table has no
# owner column, so the list returned every account's rows to any signed-in account and
# the create wrote rows nobody owned (and could drop one into another account's project
# view). Both routes now refuse for everyone, before any repository is opened, whatever
# the body or the session. Nothing is deleted: the table, the model and any rows stay.
# Reopening needs an owner column (a migration, Arch), list and create scoped to the
# session's account, the store in the account-erase plan and the unscoped-read ratchet,
# and the project id checked against the owner's own projects (HOST reads that diff).


@router.get("")
async def list_work_items(current_user: JWTClaims = Depends(get_current_user)) -> dict:
    """Closed: answers an empty list and reads nothing (see the note above)."""
    return {"work_items": [], "count": 0}


@router.post("")
async def create_work_item(current_user: JWTClaims = Depends(get_current_user)) -> dict:
    """Closed: answers 404 and writes nothing (see the note above). It takes no body, so
    no body can reach a repository or change the answer."""
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
