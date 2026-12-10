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


# Closed 2026-12-09: both routes refuse and read nothing. Reopening needs an owner
# column (a migration), an owner-scoped list and create, the store in the account-erase
# plan, and HOST's read of that diff.


@router.get("")
async def list_work_items(current_user: JWTClaims = Depends(get_current_user)) -> dict:
    """Closed: answers an empty list and reads nothing (see the note above)."""
    return {"work_items": [], "count": 0}


@router.post("")
async def create_work_item(current_user: JWTClaims = Depends(get_current_user)) -> dict:
    """Closed: answers 404 and writes nothing (see the note above). It takes no body, so
    no body can reach a repository or change the answer."""
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
