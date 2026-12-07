"""Settings "Spending limit" API (issue 2547).

Two routes: read the signed-in person's limit and Piper's count against it, and save a
new limit. The person is taken ONLY from the authenticated session
(``get_current_user``): no route here accepts an account id, and the save body is
closed to anything but the number, so one account cannot read or change another's
(HOST's condition 4, mail 01M95WZ432).

This module is the only caller of ``account_spend_store.set_cap``. No chat handler,
model output, MCP tool, connector or agent reaches it (Arch, mail 01M95W583A, item 4;
pinned in ``tests/unit/web/test_spending_limit_page_2547.py``).
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.llm import account_spend_store, account_spend_words
from services.llm.account_spend_words import LOAD_FAILED_LINE, SAVED_LINE

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/settings/spending-limit", tags=["settings-spending-limit"])


class SpendingLimitResponse(BaseModel):
    limit: float
    is_default: bool
    used_line: str
    field_label: str


class SaveLimitRequest(BaseModel):
    # Closed: an ``account_id`` or any other field in the body is refused, not ignored.
    model_config = ConfigDict(extra="forbid")

    limit: Any


class SaveLimitResponse(SpendingLimitResponse):
    # ``saved`` is False when the limit was not changed: a value that can't be a limit,
    # or a write that failed. ``message`` is then CXO's line naming the limit still in
    # force, read from the row. It is a 200 with the outcome in the body because that
    # line carries a figure, and an error's detail must be a fixed, vetted sentence.
    saved: bool
    message: str


async def _view(user_id: str) -> SpendingLimitResponse:
    view = await account_spend_store.view(user_id)
    return SpendingLimitResponse(
        limit=view.cap_usd,
        is_default=view.is_default,
        used_line=account_spend_words.used_line(view.used_usd),
        field_label=account_spend_words.FIELD_LABEL,
    )


@router.get("", response_model=SpendingLimitResponse)
async def read_limit(current_user: JWTClaims = Depends(get_current_user)) -> SpendingLimitResponse:
    try:
        return await _view(str(current_user.user_id))
    except Exception as e:
        # Never a zero or a default shown because the read failed.
        logger.error("spending_limit_read_failed", error=type(e).__name__)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=LOAD_FAILED_LINE
        ) from e


@router.put("", response_model=SaveLimitResponse)
async def save_limit(
    body: SaveLimitRequest, current_user: JWTClaims = Depends(get_current_user)
) -> SaveLimitResponse:
    """Save the signed-in person's own limit. It applies from their next message,
    because every call reads the limit fresh. The reply says "saved" only after the
    row was written and read back."""
    user_id = str(current_user.user_id)
    try:
        before = await account_spend_store.view(user_id)
    except Exception as e:
        logger.error("spending_limit_read_failed", error=type(e).__name__)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=LOAD_FAILED_LINE
        ) from e
    try:
        wanted = account_spend_store.checked_cap(body.limit)
    except ValueError:
        return await _not_saved(user_id, before.cap_usd)
    try:
        await account_spend_store.set_cap(user_id, wanted)
        after = await _view(user_id)
    except Exception as e:
        logger.error("spending_limit_save_failed", error=type(e).__name__)
        return await _not_saved(user_id, before.cap_usd)
    if abs(after.limit - wanted) > 0.005:
        logger.error("spending_limit_save_not_applied")
        return await _not_saved(user_id, after.limit)
    logger.info("spending_limit_saved", user_id=user_id)
    return SaveLimitResponse(**after.model_dump(), saved=True, message=SAVED_LINE)


async def _not_saved(user_id: str, fallback_cap_usd: float) -> SaveLimitResponse:
    """The limit was not changed. The line names the limit read back from the row now
    (CXO, mail 01M98HWGWR); if it can't be read back, the count-unreadable line instead
    of a figure."""
    try:
        now = await _view(user_id)
    except Exception as e:
        logger.error("spending_limit_read_failed", error=type(e).__name__)
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=LOAD_FAILED_LINE
        ) from e
    return SaveLimitResponse(
        **now.model_dump(),
        saved=False,
        message=account_spend_words.save_failed_line(now.limit),
    )
