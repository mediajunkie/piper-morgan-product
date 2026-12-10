"""Settings "What Piper may do" API (issue 2135, ADR-086).

Two routes: read the signed-in person's rows, and turn one off. The person is taken
ONLY from the authenticated session (``get_current_user``); no route here accepts an
account id, so one account cannot read or change another's. There is no turn-on route
in the first build: the one row shown cannot be turned on from the page.

This module and the armed offer's own principal (a later change) are the only callers
of ``services.trust.grants``' write functions. No chat handler, model output, MCP tool
or connector reaches them (pinned in ``tests/unit/web/test_what_piper_may_do_2135.py``).
"""

from __future__ import annotations

from typing import List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.trust import grant_words, grants
from services.trust.grant_words import LOAD_FAILED_LINE, TURN_OFF_FAILED_LINE

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/settings/grants", tags=["settings-grants"])


class GrantRowResponse(BaseModel):
    capability: str
    name: str
    line: str
    on: bool
    state: str
    how_line: Optional[str] = None
    can_turn_off: bool
    turn_off_button: Optional[str] = None


class GrantRowsResponse(BaseModel):
    title: str
    intro: str
    rows: List[GrantRowResponse]
    connected_apps_line: str


class TurnOffResponse(BaseModel):
    capability: str
    on: bool
    message: str
    row: GrantRowResponse


def _row(row: grant_words.Row) -> GrantRowResponse:
    return GrantRowResponse(**row.__dict__)


@router.get("", response_model=GrantRowsResponse)
async def read_grants(current_user: JWTClaims = Depends(get_current_user)) -> GrantRowsResponse:
    try:
        rows = grant_words.rows_for(await grants.list_grants(current_user.user_id))
    except Exception as e:
        # Never a list that shows everything off because the read failed.
        logger.error("grants_read_failed", error=type(e).__name__)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=LOAD_FAILED_LINE,
        ) from e
    return GrantRowsResponse(
        title=grant_words.PAGE_TITLE,
        intro=grant_words.PAGE_INTRO,
        rows=[_row(r) for r in rows],
        connected_apps_line=grant_words.CONNECTED_APPS_LINE,
    )


@router.post("/{capability}/turn-off", response_model=TurnOffResponse)
async def turn_off(
    capability: str, current_user: JWTClaims = Depends(get_current_user)
) -> TurnOffResponse:
    """Take back one capability for the signed-in person. It only narrows, so it needs
    no confirm. The reply claims "turned off" only when the service says it is off."""
    if capability not in grant_words.SHOWN:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    try:
        off = await grants.revoke(current_user.user_id, capability, how=grants.HOW_PAGE)
        after = {g.capability: g for g in await grants.list_grants(current_user.user_id)}[
            capability
        ]
    except Exception as e:
        logger.error("grant_turn_off_failed", capability=capability, error=type(e).__name__)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=TURN_OFF_FAILED_LINE,
        ) from e
    if not off or after.granted:
        logger.error("grant_turn_off_not_applied", capability=capability)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=TURN_OFF_FAILED_LINE,
        )
    logger.info("grant_turned_off", user_id=str(current_user.user_id), capability=capability)
    return TurnOffResponse(
        capability=capability,
        on=False,
        message=grant_words.turned_off_line(capability),
        row=_row(grant_words.row_for(after)),
    )
